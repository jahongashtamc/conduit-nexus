# Skill: maya_rig

## Description
Autodesk Maya rig, hierarchy, blend shapes va FBX/GLB export avtomatiklashtirish. Real Maya o'rnatilmasa, fallback orqali `blender_headless_exec` (GLB) ishlatiladi.

## Input Schema
| Field | Type | Required | Description |
|---|---|---|---|
| project | str | Yes | 3D model / rig tavsifi |
| output | str | No | Chiqarish fayl yo'li |
| app | str | No | "maya" (Autodesk Maya) |
| agent_id | str | No | Subagent ID |

## Output Schema
| Field | Type | Description |
|---|---|---|
| status | str | "COMPLETED" |
| output_path | str | Chiqarish faylning absolut yo'li |
| evidence | str | Dalil matni |
| app_used | str | "real" yoki "fallback" |

## Commands
- `build_rig` — rig qurish
- `export_fbx` — FBX export
- `export_glb` — GLB export
- `self_test` — diagnostika

## Example
```
python tools.py creative_tool maya_rig "personaj rigi" output.glb --app maya --cmd build_rig
```

## Evidence Standard
Har bir natija real GLB/FBX fayl sifatida qaytariladi. `check_goal` orqali tekshiriladi.
