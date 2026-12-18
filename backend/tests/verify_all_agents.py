"""Barcha 17 rol-agentni real vazifa bilan ketma-ket sinash (ertalabgacha tekshiruv).

Ishlatish (backend 127.0.0.1:8000 da ishlab turishi kerak):

    python backend/tests/verify_all_agents.py                 # hamma agentlar
    python backend/tests/verify_all_agents.py inst_web voice  # tanlanganlar
    python backend/tests/verify_all_agents.py --engine agy    # engine'ni majburlash

92.13: TASKS endi barcha 17 agentni qamraydi — avval faqat 11 tasi bor edi
(`inst_blender, inst_figma, inst_image, inst_video, inst_web, voice` tekshirilmasdi).
Promptlar `conduit.DEMO_TASKS` bilan bir manbadan olinadi (demo va audit bir xil
vazifa bersin). Token `conduit.py` kabi o'qiladi: env -> fayl -> config/api_token.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import conduit  # noqa: E402  (DEMO_TASKS + editor/inst_video kliplari)

FINAL = ("PASS", "FAIL", "BLOCKED", "NEEDS_INSPECTION", "INTERRUPTED")

#: 16 agentning demo prompti + inst_video (kirish klipi kerak, `task_prompt` yasaydi).
TASKS = dict(conduit.DEMO_TASKS)
TASKS.setdefault("inst_video", "Kirish fayli: <klip>\n2 soniyali qisqa video montaj qil va MP4 chiqar")


def _api_token() -> str:
    """`conduit.py` bilan bir xil manbalar: env -> env fayli -> config/api_token."""
    token = (os.environ.get("CONDUIT_API_TOKEN") or "").strip()
    if token:
        return token
    candidates = []
    env_file = (os.environ.get("CONDUIT_API_TOKEN_FILE") or "").strip()
    if env_file:
        candidates.append(env_file)
    candidates.append(os.path.join(ROOT, "config", "api_token"))
    for path in candidates:
        try:
            with open(path, encoding="utf-8") as fh:
                value = fh.read().strip()
        except OSError:
            continue
        if value:
            return value
    return ""


TOKEN = _api_token()


def req(method: str, path: str, payload: dict = None, timeout: int = 90):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"}
    if TOKEN:
        headers["x-conduit-token"] = TOKEN
    r = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
    with urllib.request.urlopen(r, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def task_prompt(agent: str) -> str:
    """Agent uchun vazifa matni; editor/inst_video kirish kliplarini tayyorlaydi."""
    if agent == "editor":
        clips = conduit._prepare_editor_demo_clips()
        if len(clips) < 2:
            raise RuntimeError("editor demo kliplari tayyorlanmadi (ffmpeg kerak)")
        return (
            f'Ikkita tayyor klipni fade bilan montaj qil: "{clips[0]}" va "{clips[1]}". '
            "Har klipdan 1.5 soniya ol, natija: montage.mp4 (joriy vazifa papkasiga saqla)"
        )
    if agent == "inst_video":
        clips = conduit._prepare_editor_demo_clips()
        if not clips:
            raise RuntimeError("inst_video uchun kirish klipi tayyorlanmadi (ffmpeg kerak)")
        return f"Kirish fayli: {clips[0]}\n2 soniyali qisqa video montaj qil va MP4 chiqar"
    return TASKS[agent]


def wait_task(tid: str, max_s: int = 900):
    t0 = time.time()
    last_step = ""
    while time.time() - t0 < max_s:
        try:
            t = req("GET", f"/api/tasks/{tid}").get("task", {})
        except Exception as exc:  # noqa: BLE001 - backend qayta ko'tarilishi mumkin, poll davom etadi
            print(f"    [so'rov xato: {exc}]", flush=True)
            time.sleep(15)
            continue
        st, step = t.get("status"), t.get("current_step")
        if (st, step) != (None, last_step):
            print(f"    {int(time.time() - t0)}s: {st} | {step}", flush=True)
            last_step = step
        if st in FINAL:
            return st, t
        time.sleep(6)
    return "TIMEOUT", {}


def main() -> int:
    argv = sys.argv[1:]
    engine = ""
    if "--engine" in argv:
        idx = argv.index("--engine")
        engine = argv[idx + 1] if idx + 1 < len(argv) else ""
        argv = argv[:idx] + argv[idx + 2:]
    agents = argv or list(TASKS)
    results = {}
    for agent in agents:
        print(f"\n=== {agent}", flush=True)
        try:
            payload = {"prompt": task_prompt(agent), "target_agent": agent,
                       "execution_mode": "standard"}
            if engine:
                payload["engine"] = engine
            resp = req("POST", "/api/tasks", payload)
            tid = resp.get("task_id") or (resp.get("task") or {}).get("task_id")
            if not tid:
                raise RuntimeError(f"task_id yo'q: {json.dumps(resp, ensure_ascii=False)[:200]}")
        except (urllib.error.URLError, RuntimeError, KeyError) as exc:
            results[agent] = f"CREATE-ERROR: {exc}"
            print(f"  -> {results[agent]}", flush=True)
            continue
        st, t = wait_task(tid)
        ev = str(t.get("evidence") or "")[:140].replace("\n", " ")
        results[agent] = f"{st} ({t.get('total_duration')}s): {ev}"
        print(f"  -> {results[agent]}", flush=True)

    print("\n===== YAKUNIY NATIJALAR =====", flush=True)
    ok = 0
    for a, r in results.items():
        passed = r.startswith("PASS")
        ok += 1 if passed else 0
        print(f"[{'PASS' if passed else 'XATO'}] {a}: {r}", flush=True)
    print(f"\n{ok}/{len(results)} PASS", flush=True)
    return 0 if ok == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
