# Skill: resolve_timeline

## Description
DaVinci Resolve cut list, timeline assemble, LUT va color grading avtomatiklashtirish. Real DaVinci o'rnatilmasa, fallback orqali `video_render` (FFmpeg/MP4) ishlatiladi.

## Input Schema
| Field | Type | Required | Description |
|---|---|---|---|
| project | str | Yes | Loyiha / kliplar ro'yxati |
| output | str | No | Chiqarish fayl yo'li |
| app | str | No | "davinci" (DaVinci Resolve) |
| agent_id | str | No | Subagent ID |

## Output Schema
| Field | Type | Description |
|---|---|---|
| status | str | "COMPLETED" |
| output_path | str | Chiqarish faylning absolut yo'li |
| evidence | str | Dalil matni |
| app_used | str | "real" yoki "fallback" |

## Commands
- `assemble_timeline` — timeline tuzish
- `export_render` — export va render
- `apply_lut` — LUT qo'llash
- `self_test` — diagnostika

## Example
```
python tools.py creative_tool resolve_timeline "intervyu kliplari montaj" output.mp4 --app davinci --cmd assemble_timeline
```

## Evidence Standard
Har bir natija real MP4 fayl sifatida qaytariladi. `check_goal` orqali tekshiriladi.
