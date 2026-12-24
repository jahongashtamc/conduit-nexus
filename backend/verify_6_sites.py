"""6 ta ko'rsatish saytini Playwright probe bilan to'liq tekshirish."""
import sys
import os
import json
import tempfile

sys.path.insert(0, os.path.abspath("backend"))

import site_store
import site_qa

GOALS = [
    ("travel", "Bali va Maldiv orollariga lyuks sayohat sayti kerak: turlar, bron qilish, USD/UZS valyuta"),
    ("hardware_pc", "Gaming kompyuter va PC hardware do'koni: RTX vidokartalar, konfigurator, FPS benchmark, savat"),
    ("real_estate", "Toshkentda turar-joy majmuasi uchun ko'chmas mulk sayti: ipoteka kalkulyatori, ko'rikka yozilish, floorplan"),
    ("restaurant_cafe", "Menga kafe uchun sayt yarat: menyu bo'limlari, taom galereyasi, stol band qilish, cart"),
    ("ecommerce_fashion", "Ayollar kiyimlari moda do'koni: kolleksiya, o'lcham-rang variant picker, savat, wishlist, lookbook"),
    ("saas_ai", "AI analytics SaaS platforma uchun sayt: API, narxlar, interactive terminal, comparison table"),
]

results = []

for archetype, goal in GOALS:
    print(f"\n{'='*60}")
    print(f"Verifying: {archetype}")
    print(f"{'='*60}")

    root = tempfile.mkdtemp(prefix="conduit_verify_")
    result = site_store.generate_site(goal, root=root, measure=False)
    slug = result.get("slug", "")
    site_dir = os.path.join(root, slug)
    out_dir = os.path.join(root, f"ev_{slug}")

    eval_result = site_qa.evaluate_site(site_dir, out_dir=out_dir, timeout=120)

    probe = eval_result.get("probe", {})
    three_d = probe.get("three_d", {})

    site_result = {
        "archetype": archetype,
        "slug": slug,
        "eval_ok": eval_result.get("ok"),
        "static_ok": eval_result.get("static", {}).get("ok"),
        "probe_ok": probe.get("ok"),
        "console_errors": probe.get("console_errors", []),
        "network_failures": probe.get("network_failures", []),
        "three_d_active_pixels": three_d.get("active_pixels"),
        "three_d_ok": three_d.get("ok"),
        "screenshots": eval_result.get("screenshots", []),
        "issues": eval_result.get("issues", []),
    }
    results.append(site_result)

    print(f"  eval_ok: {site_result['eval_ok']}")
    print(f"  static_ok: {site_result['static_ok']}")
    print(f"  probe_ok: {site_result['probe_ok']}")
    print(f"  3D pixels: {site_result['three_d_active_pixels']}")
    print(f"  console_errors: {len(site_result['console_errors'])}")
    print(f"  network_failures: {len(site_result['network_failures'])}")
    print(f"  issues: {len(site_result['issues'])}")

# Summary
print(f"\n{'='*60}")
print(f"FINAL VERIFICATION SUMMARY: {len(results)} sites")
print(f"{'='*60}")
all_pass = True
for r in results:
    status = "PASS" if (r["eval_ok"] and r["probe_ok"] and r["static_ok"]) else "FAIL"
    if status == "FAIL":
        all_pass = False
    print(f"  {r['archetype']:20s} {status} (pixels={r['three_d_active_pixels']}, errors={len(r['console_errors'])})")

print(f"\nOverall: {'ALL PASS' if all_pass else 'SOME FAILED'}")

# Save report
report_path = os.path.join(tempfile.gettempdir(), "conduit_final_verification.json")
with open(report_path, "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, indent=2)
print(f"\nReport saved to: {report_path}")

sys.exit(0 if all_pass else 1)
