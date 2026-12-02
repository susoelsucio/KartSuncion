#!/usr/bin/env python3
"""
KartSuncion - Corrige el logo hecho con Gemini (decía "KARTSUCIÓN", sin la N).

Uso: python3 logo_corregir.py logo/kartsuncion-gemini-original.png SALIDA.png

Conserva todo el dibujo y pinta encima un cartel de madera nuevo con el nombre bien escrito:
letras redondeadas con las franjas de la bandera (rojo, blanco, azul), contorno oscuro y una
leve curva, imitando el estilo del original. Después hay que quitarle el fondo de cuadritos con
logo_transparente.py.
"""
import math, random, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ent, sal = sys.argv[1], sys.argv[2]
TEXTO = "KARTSUNCION"
FUENTE = "/usr/share/fonts/truetype/nanum/NanumSquareRoundB.ttf"
ROJO, BLANCO, AZUL = (213, 52, 44), (250, 246, 238), (36, 70, 160)
TINTA = (74, 40, 26)            # contorno marrón oscuro, como el del dibujo
MADERA, MADERA_OSC = (176, 116, 64), (140, 86, 44)

img = Image.open(ent).convert("RGB")
W, H = img.size
random.seed(3)

# ---- cartel de madera (algo arqueado), por delante de la escena
x0, x1, y0, y1, arco = 300, 1078, 206, 408, 14


def borde(x, base):
    """Altura del borde del cartel en x: leve arco hacia arriba en el centro."""
    u = (x - x0) / (x1 - x0)
    return base - arco * math.sin(math.pi * u)


pts = [(x, borde(x, y0)) for x in range(x0, x1 + 1, 8)] + \
      [(x, borde(x, y1)) for x in range(x1, x0 - 1, -8)]
forma = Image.new("L", (W, H), 0)
ImageDraw.Draw(forma).polygon(pts, fill=255)
madera = Image.new("RGBA", (W, H), MADERA + (255,))
dm = ImageDraw.Draw(madera)
for k in range(y0 - arco, y1 + 1, 2):                 # más oscura hacia abajo (volumen)
    t = max(0.0, (k - y0) / (y1 - y0))
    c = tuple(int(a * (1 - 0.22 * t)) for a in MADERA)
    dm.line([(x0, k), (x1, k)], fill=c + (255,))
for _ in range(30):                                   # vetas de la madera
    y = random.uniform(y0 + 14, y1 - 14)
    xa = random.uniform(x0 + 10, x1 - 120)
    xb = min(x1 - 10, xa + random.uniform(120, 380))
    dm.line([(xa, borde(xa, y)), (xb, borde(xb, y))], fill=MADERA_OSC + (255,), width=random.choice((2, 3, 4)))
dm.line([(x0 + 10, borde(x0 + 10, y0 + 10)), (x1 - 10, borde(x1 - 10, y0 + 10))], fill=(205, 150, 95, 255), width=5)  # luz arriba
capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
capa.paste(madera, (0, 0), forma)
d = ImageDraw.Draw(capa)
d.line(pts + [pts[0]], fill=TINTA + (255,), width=8, joint="curve")
for x in (x0 + 26, x1 - 26):                          # clavos
    for yb in (y0 + 24, y1 - 24):
        y = borde(x, yb)
        d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(90, 90, 96, 255), outline=TINTA + (255,), width=2)
img.paste(capa, (0, 0), capa)

# ---- letras: máscara del texto, franjas de la bandera, contorno y curva
tam = 200
f = ImageFont.truetype(FUENTE, tam)
while f.getbbox(TEXTO)[2] - f.getbbox(TEXTO)[0] > (x1 - x0) - 110:
    tam -= 4
    f = ImageFont.truetype(FUENTE, tam)
bb = f.getbbox(TEXTO)
tw, th = bb[2] - bb[0], bb[3] - bb[1]
pad = 30
masc = Image.new("L", (tw + 2 * pad, th + 2 * pad), 0)
ImageDraw.Draw(masc).text((pad - bb[0], pad - bb[1]), TEXTO, font=f, fill=255)
ALTO = 128                                            # letras altas, como las del dibujo
esc = ALTO / th
masc = masc.resize((masc.width, int(masc.height * esc)), Image.LANCZOS)
pad, th = int(pad * esc), ALTO
contorno = masc.filter(ImageFilter.MaxFilter(17))     # contorno grueso
sombra = contorno.filter(ImageFilter.GaussianBlur(4))

relleno = Image.new("RGB", masc.size, BLANCO)
dr = ImageDraw.Draw(relleno)
dr.rectangle([0, 0, masc.width, pad + th * 0.36], fill=ROJO)
dr.rectangle([0, pad + th * 0.66, masc.width, masc.height], fill=AZUL)
brillo = Image.new("L", masc.size, 0)                 # brillo suave arriba de cada franja
ImageDraw.Draw(brillo).rectangle([0, pad, masc.width, pad + th * 0.12], fill=60)

letras = Image.new("RGBA", masc.size, (0, 0, 0, 0))
letras.paste(Image.new("RGBA", masc.size, (40, 20, 10, 110)), (5, 7), sombra)
letras.paste(Image.new("RGBA", masc.size, TINTA + (255,)), (0, 0), contorno)
letras.paste(relleno, (0, 0), masc)
letras.paste(Image.new("RGBA", masc.size, (255, 255, 255, 255)), (0, 0),
             Image.composite(brillo, Image.new("L", masc.size, 0), masc))

# curva: cada columna sube según el arco del cartel
curvo = Image.new("RGBA", letras.size, (0, 0, 0, 0))
for x in range(letras.width):
    u = x / (letras.width - 1)
    dy = int(round(arco * 1.4 * math.sin(math.pi * u)))
    col = letras.crop((x, 0, x + 1, letras.height))
    curvo.paste(col, (x, -dy))
cx, cy = (x0 + x1) // 2, (y0 + y1) // 2 + 4
img.paste(curvo, (cx - curvo.width // 2, cy - curvo.height // 2), curvo)
img.save(sal)
print("LOGO CORREGIDO", sal, "fuente", tam)
