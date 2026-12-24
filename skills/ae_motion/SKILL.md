# Skill: ae_motion

## Description
After Effects keyframe, easing, mask va kinetic matn animatsiyasi uchun tool. Real After Effects o'rnatilmasa, fallback orqali `anim_render` (FFmpeg/GIF) ishlatiladi.

## Input Schema
| Field | Type | Required | Description |
|---|---|---|---|
| project | str | Yes | Animatsiya tavsifi / klip yo'li |
| output | str | No | Chiqarish fayl yo'li |
| app | str | No | "ae" (After Effects) |
| agent_id | str | No | Subagent ID |

## Output Schema
| Field | Type | Description |
|---|---|---|
| status | str | "COMPLETED" |
| output_path | str | Chiqarish faylning absolut yo'li |
| evidence | str | Dalil matni (real fayl yoki fallback izoh) |
| app_used | str | "real" yoki "fallback" |

## Commands
- `keyframe_anim` — keyframe animatsiyasi
- `kinetic_text` — harakatli matn
- `mask_reveal` — maska bilan ochilish
- `self_test` — diagnostika

## Example
```
python tools.py creative_tool ae_motion "qizl-kok logo animatsiyasi" output.gif --app ae --cmd keyframe_anim
```

## Evidence Standard
Har bir natija real fayl (MP4/GIF) yoki skrinshot sifatida qaytariladi. `check_goal` orqali tekshiriladi, `verdict: PASS` shart.
