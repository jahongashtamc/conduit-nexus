"""Hunyuan3D-2mini (shape-only) runner — WSL ichida, ai3d-hunyuan-venv python bilan.

92.12: TripoSR'dan keyingi nomzod. Faqat geometriya (tekstura yo'q) — Conduit
zanjiri ham GLB geometriyasi bilan ishlaydi. Chaqirish shartnomasi TripoSR bilan
bir xil: `<image> --output-dir <dir>`; natija `<dir>/mesh.glb` bo'lib yoziladi,
stdout'da bitta JSON qator (o'lchov: vaqt, peak VRAM, uchburchaklar, seed).

  ~/ai3d-hunyuan-venv/bin/python /mnt/c/.../backend/ai3d/hunyuan_run.py \
      chair.png --output-dir out/ [--steps 5] [--octree 380] [--chunks 20000]

`--subfolder` bilan model varianti tanlanadi: `hunyuan3d-dit-v2-mini-turbo`
(default, 5 qadam), `hunyuan3d-dit-v2-mini` (50 qadam), `...-mini-fast`.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

DEFAULT_MODEL = "tencent/Hunyuan3D-2mini"
DEFAULT_SUBFOLDER = "hunyuan3d-dit-v2-mini-turbo"
DEFAULT_REPO = os.path.expanduser("~/ai3d/Hunyuan3D-2")


def _fail(message: str) -> int:
    print(json.dumps({"success": False, "error": message}, ensure_ascii=False))
    return 1


def _has_transparency(image) -> bool:
    """RGBA rasmda haqiqiy shaffof fon bormi (alpha hamma joyda 255 emasmi)."""
    if image.mode != "RGBA":
        return False
    import numpy as np  # noqa: PLC0415 - faqat WSL venvda

    alpha = np.asarray(image)[..., 3]
    return bool(alpha.min() < 255)


def _prefetch_model(model: str, subfolder: str, variant: str) -> None:
    """Kerakli 2 faylni (`config.yaml`, `model.<variant>.safetensors`) yuklaydi.

    Repo standart snapshot'i `subfolder/*` ni oladi — `.ckpt` va `.safetensors`
    ikkisi ham (7.6 GB). Bizga faqat safetensors kerak (3.8 GB), shuning uchun
    oldindan yuklab, `HY3DGEN_MODELS` keshiga havola qo'yamiz: `smart_load_model`
    papka bor bo'lsa HF ga umuman murojaat qilmaydi.
    """
    base = os.path.expanduser(os.environ.get("HY3DGEN_MODELS") or "~/.cache/hy3dgen")
    target = os.path.join(base, model, subfolder)
    ckpt_name = f"model.{variant}.safetensors" if variant else "model.safetensors"
    if os.path.isfile(os.path.join(target, ckpt_name)) and os.path.isfile(os.path.join(target, "config.yaml")):
        return
    from huggingface_hub import snapshot_download  # noqa: PLC0415 - faqat WSL venvda

    snapshot = snapshot_download(
        repo_id=model, allow_patterns=[f"{subfolder}/config.yaml", f"{subfolder}/{ckpt_name}"]
    )
    source = os.path.join(snapshot, subfolder)
    os.makedirs(target, exist_ok=True)
    for name in ("config.yaml", ckpt_name):
        link = os.path.join(target, name)
        if not os.path.exists(link):
            os.symlink(os.path.join(source, name), link)


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError) as exc:
        print(f"[hunyuan] stdout UTF-8 ga o'tkazilmadi: {exc}", file=sys.stderr)

    parser = argparse.ArgumentParser(description="Hunyuan3D-2mini shape-only -> GLB")
    parser.add_argument("image", help="kirish rasmi (fon shaffof bo'lsa eng yaxshi)")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--repo", default=os.environ.get("HUNYUAN_REPO") or DEFAULT_REPO)
    parser.add_argument("--model", default=os.environ.get("HUNYUAN_MODEL") or DEFAULT_MODEL)
    parser.add_argument("--subfolder", default=os.environ.get("HUNYUAN_SUBFOLDER") or DEFAULT_SUBFOLDER)
    parser.add_argument("--variant", default="fp16")
    parser.add_argument("--dtype", default="fp16", choices=["fp16", "fp32", "bf16"],
                        help="hisoblash aniqligi; GTX 1080 Ti (Pascal) fp16 ni sekin bajaradi — fp32 sinab ko'ring")
    parser.add_argument("--steps", type=int, default=0, help="0 -> turbo bo'lsa 5, aks holda 50")
    parser.add_argument("--guidance", type=float, default=7.5)
    parser.add_argument("--octree", type=int, default=256)
    parser.add_argument("--chunks", type=int, default=8000)
    parser.add_argument("--seed", type=int, default=12345)
    parser.add_argument("--flashvdm", action="store_true",
                        help="FlashVDM topk dekoder + turbo VAE (octree 256+ da dekodlashni ~10x tezlashtiradi)")
    parser.add_argument("--topk-mode", default="merge", choices=["mean", "merge"])
    parser.add_argument("--no-rembg", action="store_true", help="fonni o'zim ajratganman")
    args = parser.parse_args()

    if not os.path.isfile(args.image):
        return _fail(f"rasm topilmadi: {args.image}")
    if not os.path.isdir(args.repo):
        return _fail(f"Hunyuan3D-2 repo topilmadi: {args.repo} (HUNYUAN_REPO)")

    sys.path.insert(0, args.repo)
    try:
        import torch  # noqa: PLC0415
        from PIL import Image  # noqa: PLC0415
        from hy3dgen.shapegen import Hunyuan3DDiTFlowMatchingPipeline  # noqa: PLC0415
    except Exception as exc:  # noqa: BLE001 - muhit to'liq emas
        return _fail(f"import xatosi: {type(exc).__name__}: {exc}")

    if not torch.cuda.is_available():
        return _fail("CUDA ko'rinmaydi — WSL GPU yo'li ochilmagan")

    image = Image.open(args.image)
    if image.mode != "RGBA" or (not args.no_rembg and not _has_transparency(image)):
        if args.no_rembg:
            image = image.convert("RGBA")
        else:
            try:
                from hy3dgen.rembg import BackgroundRemover  # noqa: PLC0415

                image = BackgroundRemover()(image.convert("RGB")).convert("RGBA")
            except Exception as exc:  # noqa: BLE001 - rembg modeli/onnxruntime
                return _fail(f"fon ajratilmadi (rembg): {type(exc).__name__}: {exc}")
    elif image.mode == "RGB":
        image = image.convert("RGBA")

    steps = args.steps or (5 if "turbo" in args.subfolder else 50)
    torch_dtype = {"fp16": torch.float16, "fp32": torch.float32, "bf16": torch.bfloat16}[args.dtype]
    started = time.time()
    try:
        _prefetch_model(args.model, args.subfolder, args.variant)
        pipeline = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained(
            args.model,
            subfolder=args.subfolder,
            variant=args.variant,
            dtype=torch_dtype,
            device="cuda",
        )
        if args.flashvdm:
            # Turbo VAE (hunyuan3d-vae-v2-mini-turbo) — .ckpt nusxasini yuklamaymiz.
            _prefetch_model(args.model, "hunyuan3d-vae-v2-mini-turbo", args.variant)
            pipeline.enable_flashvdm(topk_mode=args.topk_mode)
        load_seconds = round(time.time() - started, 2)
        torch.cuda.reset_peak_memory_stats()
        mesh = pipeline(
            image=image,
            num_inference_steps=steps,
            guidance_scale=args.guidance,
            octree_resolution=args.octree,
            num_chunks=args.chunks,
            generator=torch.manual_seed(args.seed),
            output_type="trimesh",
            enable_pbar=False,
        )[0]
    except Exception as exc:  # noqa: BLE001 - CUDA OOM / model xatosi
        tail = ""
        if "torch" in sys.modules and torch.cuda.is_available():
            tail = f"; peak_vram_mb={torch.cuda.max_memory_allocated() // 1048576}"
        return _fail(f"pipeline xatosi: {type(exc).__name__}: {str(exc)[:300]}{tail}")

    os.makedirs(args.output_dir, exist_ok=True)
    out_path = os.path.join(args.output_dir, "mesh.glb")
    mesh.export(out_path)
    payload = {
        "success": True,
        "path": out_path,
        "bytes": os.path.getsize(out_path),
        "triangles": int(len(mesh.faces)),
        "vertices": int(len(mesh.vertices)),
        "model": f"{args.model}/{args.subfolder}",
        "dtype": args.dtype,
        "steps": steps,
        "guidance": args.guidance,
        "octree": args.octree,
        "chunks": args.chunks,
        "seed": args.seed,
        "load_seconds": load_seconds,
        "inference_seconds": round(time.time() - started - load_seconds, 2),
        "flashvdm": bool(args.flashvdm),
        "seconds": round(time.time() - started, 2),
        "peak_vram_mb": int(torch.cuda.max_memory_allocated() // 1048576),
    }
    print(json.dumps(payload, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
