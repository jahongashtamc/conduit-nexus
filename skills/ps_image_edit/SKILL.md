# Skill: ps_image_edit

## Description
Photoshop qatlam, maska, retouch, adjustment layers va PSD export avtomatiklashtirish. Real Photoshop o'rnatilmasa, fallback orqali `gen_image` (PIL/PNG) ishlatiladi.

## Input Schema
| Field | Type | Required | Description |
|---|---|---|---|
| project | str | Yes | Rasm / tekstura tavsifi |
| output | str | No | Chiqarish fayl yo'li |
| app | str | No | "ps" (Photoshop) |
| agent_id | str | No | Subagent ID |

## Output Schema
| Field | Type | Description |
|---|---|---|
| status | str | "COMPLETED" |
| output_path | str | Chiqarish faylning absolut yo'li |
| evidence | str | Dalil matni |
| app_used | str | "real" yoki "fallback" |

## Commands
- `layer_add` — qatlam qo'shish
- `mask_create` — maska yaratish
- `retouch` — retouch
- `adjustment` — rang/tontik adjustment
- `psd_export` — PSD export
- `self_test` — diagnostika

## Example
```
python tools.py creative_tool ps_image_edit "brand teksturasi" output.png --app ps --cmd retouch
```

## Evidence Standard
Har bir natija real PNG/PSD fayl sifatida qaytariladi. `check_goal` orqali tekshiriladi.
