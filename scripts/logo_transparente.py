#!/usr/bin/env python3
"""
KartSuncion - Quita el fondo de cuadritos (el "falso transparente" que quedó pegado en el JPEG)
del logo del director y lo instala en el juego.

Uso: python3 logo_transparente.py logo/logo-kartsuncion.jpeg stk-code/data

Rellena desde los bordes todos los píxeles claros y grises (blanco y gris del damero) hasta
chocar con el contorno oscuro del dibujo; el borde se suaviza para que no quede halo blanco.
Genera:
  logo/logo-kartsuncion.png          (copia transparente, para usar en cualquier lado)
  DATA/gui/icons/logo.png           (menú principal)
"""
import os, sys
from collections import deque
from PIL import Image, ImageFilter

ent, data = sys.argv[1], sys.argv[2]
img = Image.open(ent).convert("RGB")
W, H = img.size
px = img.load()


def es_fondo(c):
    r, g, b = c
    return min(r, g, b) > 150 and max(r, g, b) - min(r, g, b) < 26


fondo = bytearray(W * H)
cola = deque()
for x in range(W):
    for y in (0, H - 1):
        cola.append((x, y))
for y in range(H):
    for x in (0, W - 1):
        cola.append((x, y))
while cola:
    x, y = cola.popleft()
    k = y * W + x
    if fondo[k] or not es_fondo(px[x, y]):
        continue
    fondo[k] = 1
    if x > 0: cola.append((x - 1, y))
    if x < W - 1: cola.append((x + 1, y))
    if y > 0: cola.append((x, y - 1))
    if y < H - 1: cola.append((x, y + 1))

alfa = Image.frombytes("L", (W, H), bytes(0 if f else 255 for f in fondo))
# un píxel hacia adentro (se come el halo claro del JPEG) y borde suave
alfa = alfa.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.8))
salida = img.convert("RGBA")
salida.putalpha(alfa)
salida = salida.crop(salida.getbbox())   # sin márgenes vacíos

base = os.path.splitext(ent)[0]
salida.save(base + ".png")
juego = salida.copy()
juego.thumbnail((1024, 1024), Image.LANCZOS)
juego.save(os.path.join(data, "gui", "icons", "logo.png"))   # logo del menú principal
print("LOGO", salida.size, "->", base + ".png")
