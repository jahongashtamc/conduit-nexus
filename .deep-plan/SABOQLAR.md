# SABOQLAR

- PASS faqat "fayl bor" degani: `evidence_gate` rasm mazmunini tekshirmaydi. Rasm so'ralganda natijani piksel bilan tekshir (markaziy piksel, bbox nisbati), aks holda PASS yolg'on ishonch beradi.
- O'zbekcha so'zlar qo'shimchali: kalit so'z qidiruvida so'z chegarasi yetarli emas ("klinika" != "klinikasi"). Uzun kalitga 1..6 harf qo'shimcha ruxsat, qisqa va ko'p ma'noli ("kurs") — aniq so'z.
- "shop" kabi inglizcha umumiy so'zni arxetip kalitiga qo'shma: "Barber Shop" ni ecommerce qilib yubordi. Har yangi kalit so'zdan keyin mavjud testlarni yugur.
- Engine buyrug'ini `config/engine.json` dagi `command_template` dan yig' — har CLI o'z flagiga ega (hermes `-z`, claude/agy `-p`). Taxmin qilingan `-p` hermesda exit 2 beradi.
- LLM zaxira yo'lini faqat matnga emas, tuzilmaga ham ber (`site_spec.build_spec` runneri): aks holda birlamchi engine yiqilsa tuzilma doim standart qoladi.
- Yangi arxetip ishlay boshlaganda uning CSS modullari ham ko'rinadi: `site_qa.evaluate_site` ni tirik yurgiz — kontrast xatolari (2.91) faqat shunda chiqadi; `contrast_issues()` accent2 ni tekshirmaydi.
