# Skill: maya_anim

## Description
Autodesk Maya animatsiya retargeting, keyframe, hierarchy export avtomatiklashtirish. Real Maya o'rnatilmasa, fallback orqali `blender_headless_exec` (GLB/MP4) ishlatiladi.

## Input Schema
| Field | Type | Required | Description |
|---|---|---|---|
| project | str | Yes | Animatsiya tavsifi |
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
- `animate` — animatsiya
- `retarget` — retargeting
- `export_fbx` — FBX export
- `self_test` — diagnostika

## Example
```
python tools.py creative_tool maya_anim "personaj yurish animatsiyasi" output.glb --app maya --cmd animate
```

## Evidence Standard
Har bir natija real GLB/MP4 fayl sifatida qaytariladi. `check_goal` orqali tekshiriladi.
