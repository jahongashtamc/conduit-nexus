"""Haqiqiy loyiha quvurini API orqali sinash (demo, katta loyiha MVP)."""
import io
import json
import time
import urllib.request
from pathlib import Path

BASE = "http://127.0.0.1:8000"
TOKEN = (Path(__file__).resolve().parent.parent / "config" / "api_token").read_text(encoding="utf-8").strip()
HEADERS = {"Content-Type": "application/json", "x-conduit-token": TOKEN}


def call(method: str, path: str, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(BASE + path, data=data, headers=HEADERS, method=method)
    with urllib.request.urlopen(req, timeout=120) as resp:
        return json.loads(resp.read().decode())


goal = (
    "Conduit uchun 'Loyihalar' bo'limi haqida qisqa landing sahifa tayyorla: "
    "katta loyihalarni bosqichlarga bo'lish afzalligi, 3 ta asosiy imkoniyat, "
    "chaqiruv tugmasi. Natijani dalil (render/report) bilan yakunla."
)
project = call("POST", "/api/projects", {"goal": goal, "budget_tokens": 2_000_000})
pid = project["project_id"]
print("project:", pid, "phases:", [p["agent"] for p in project["phases"]])

for i in range(90):
    time.sleep(10)
    data = call("GET", f"/api/projects/{pid}")
    phases = " ".join(f"{p['idx']}:{p['agent']}={p['status']}" for p in data["phases"])
    print(f"[{10*(i+1)}s] {data['status']} tokens={data['tokens_used']} | {phases}")
    if data["status"] in ("done", "blocked"):
        break

result = call("GET", f"/api/projects/{pid}")
out = Path("workspaces/bench") / f"project_{pid}.json"
out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print("FINAL:", result["status"])
for p in result["phases"]:
    print(p["idx"], p["agent"], p["status"], (p.get("output") or "")[:120].replace("\n", " "))
print("saved:", out)
