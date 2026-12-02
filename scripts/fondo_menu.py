#!/usr/bin/env python3
"""
KartSuncion - Fondo de los menús a partir de un render de la pista.
Uso: python3 fondo_menu.py RENDER.png RUTA/stk-code/data/skins
Oscurece y desenfoca un poco para que se lean los menús, con franjas de la bandera abajo.
"""
import os, sys
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

src = Image.open(sys.argv[1]).convert("RGB")
skins = sys.argv[2]
for carpeta, tam in (("common", (2048, 1024)), ("cartoon", (1920, 1080))):
    w, h = tam
    r = src.copy()
    esc = max(w / r.width, h / r.height)
    r = r.resize((int(r.width * esc) + 1, int(r.height * esc) + 1), Image.LANCZOS)
    x0, y0 = (r.width - w) // 2, (r.height - h) // 2
    r = r.crop((x0, y0, x0 + w, y0 + h)).filter(ImageFilter.GaussianBlur(2.2))
    r = ImageEnhance.Brightness(r).enhance(0.62)
    r = ImageEnhance.Color(r).enhance(1.15)
    d = ImageDraw.Draw(r)
    fr = int(h * 0.012)
    for k, c in enumerate(((213, 43, 30), (255, 255, 255), (0, 56, 168))):
        d.rectangle([0, h - (3 - k) * fr, w, h - (2 - k) * fr], fill=c)
    r.save(os.path.join(skins, carpeta, "background.jpg"), quality=90)
print("FONDO OK")
