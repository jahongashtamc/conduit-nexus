# Skill: premiere_cut

## Description
Premiere Pro cut, transition, speed ramp va XML interchange avtomatiklashtirish. Real Premiere o'rnatilmasa, fallback orqali `video_render` (FFmpeg/MP4) ishlatiladi.

## Input Schema
| Field | Type | Required | Description |
|---|---|---|---|
| project | str | Yes | Loyiha / kliplar |
| output | str | No | Chiqarish fayl yo'li |
| app | str | No | "premiere" (Premiere Pro) |
| agent_id | str | No | Subagent ID |

## Output Schema
| Field | Type | Description |
|---|---|---|
| status | str | "COMPLETED" |
| output_path | str | Chiqarish faylning absolut yo'li |
| evidence | str | Dalil matni |
| app_used | str | "real" yoki "fallback" |

## Commands
- `cut` — kesish
- `transition` — o'tish (fade/dissolve/wipe)
- `speed_ramp` — tezlik o'zgartirish
- `xml_export` — XML interchange export
- `self_test` — diagnostika

## Example
```
python tools.py creative_tool premiere_cut "reklama videosi montaj" output.mp4 --app premiere --cmd cut
```

## Evidence Standard
Har bir natija real MP4 fayl sifatida qaytariladi. `check_goal` orqali tekshiriladi.
