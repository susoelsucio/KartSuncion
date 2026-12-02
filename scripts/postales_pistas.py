#!/usr/bin/env python3
"""
KartSuncion - Miniaturas de las pistas para la pantalla de selección ("postales").

Uso: python3 postales_pistas.py [CODIGO ...]      (sin argumentos: todas las de POSTALES)

Las vistas de largada de las pistas de calle se parecen mucho entre sí. Cada postal combina:
  - la vista de largada (blender/vistas_CODE/largada.png), oscurecida y teñida con el color de la pista
  - el dibujo del circuito, sacado de la red de conducción (quads.xml): cada trazado tiene otra forma
  - el nombre y un subtítulo con lo que caracteriza a la pista
Escribe stk-assets/tracks/CODE/screenshot.jpg.
"""
import os, re, sys
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
NEGRITA = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
W, H = 960, 540

#  código: (nombre, subtítulo, color, noche)
POSTALES = {
    "asu_villamorra":       ("Villa Morra", "Tormenta, raudales y cables", (40, 150, 70), False),
    "asu_villamorra_noche": ("Villa Morra de noche", "Faroles, boliches y faros", (110, 60, 170), True),
    "asu_mcallopez":        ("Mariscal López", "Subidas, bajadas y colectivos", (200, 45, 40), False),
    "asu_eusebioayala":     ("Eusebio Ayala", "Empedrado que sacude", (215, 120, 25), False),
    "asu_costanera":        ("La Costanera", "A la orilla del río", (30, 110, 200), False),
    "asu_mercado4":         ("Mercado 4", "Pasillos de juguete", (230, 170, 20), False),
}


def trazado(code):
    """Centros de los quads de la red de conducción (x, z del juego), en orden."""
    txt = open(os.path.join(RAIZ, "stk-assets", "tracks", code, "quads.xml"), encoding="utf-8").read()
    quads = []
    for m in re.finditer(r"<quad\s+([^/]*)/>", txt):
        pts = []
        for k in range(4):
            v = re.search(r'p%d="([^"]+)"' % k, m.group(1)).group(1)
            if ":" in v:  # referencia a un punto de otro quad: "quad:punto"
                qi, pi = map(int, v.split(":"))
                pts.append(quads[qi][pi])
            else:
                x, y, z = map(float, v.split())
                pts.append((x, z))
        quads.append(pts)
    return [(sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4) for q in quads]


def texto_borde(d, xy, txt, fuente, relleno, borde=(0, 0, 0), ancho=4):
    d.text(xy, txt, font=fuente, fill=relleno, stroke_width=ancho, stroke_fill=borde)


def postal(code):
    nombre, sub, color, noche = POSTALES[code]
    base = os.path.join(RAIZ, "blender", "vistas_" + code, "largada.png")
    if not os.path.exists(base):
        base = os.path.join(RAIZ, "stk-assets", "tracks", code, "screenshot.jpg")
    im = Image.open(base).convert("RGB").resize((W, H), Image.LANCZOS)
    im = ImageEnhance.Brightness(im).enhance(0.35 if noche else 0.62)
    if noche:
        im = Image.blend(im, Image.new("RGB", (W, H), (20, 25, 70)), 0.35)
    im = Image.blend(im, Image.new("RGB", (W, H), color), 0.28)
    d = ImageDraw.Draw(im, "RGBA")

    # franja de color abajo con el nombre y el subtítulo
    d.rectangle([0, H - 150, W, H], fill=color + (215,))
    d.rectangle([0, H - 156, W, H - 150], fill=(255, 255, 255, 230))
    f1, f2 = ImageFont.truetype(NEGRITA, 64), ImageFont.truetype(NEGRITA, 36)
    texto_borde(d, (34, H - 142), nombre, f1, (255, 255, 255), ancho=5)
    texto_borde(d, (38, H - 64), sub, f2, (255, 240, 200), ancho=3)

    # dibujo del circuito arriba a la derecha
    pts = trazado(code)
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    caja = (W - 420, 24, W - 30, H - 180)          # x0, y0, x1, y1
    esc = min((caja[2] - caja[0]) / (max(xs) - min(xs)), (caja[3] - caja[1]) / (max(ys) - min(ys)))
    cx, cy = (max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2
    mx, my = (caja[0] + caja[2]) / 2, (caja[1] + caja[3]) / 2
    # en el juego, z crece hacia "adelante": se invierte para que el norte quede arriba
    pp = [(mx + (x - cx) * esc, my - (y - cy) * esc) for x, y in pts]
    pp.append(pp[0])
    d.line(pp, fill=(0, 0, 0, 255), width=22, joint="curve")
    d.line(pp, fill=(255, 255, 255, 255), width=12, joint="curve")
    d.line(pp, fill=color + (255,), width=5, joint="curve")
    sx, sy = pp[0]
    for k in range(4):  # largada: cuadritos de bandera
        for j in range(2):
            c = (255, 255, 255) if (k + j) % 2 == 0 else (0, 0, 0)
            d.rectangle([sx - 16 + k * 8, sy - 8 + j * 8, sx - 9 + k * 8, sy - 1 + j * 8], fill=c)

    salida = os.path.join(RAIZ, "stk-assets", "tracks", code, "screenshot.jpg")
    im.save(salida, quality=90)
    print("POSTAL", salida)


if __name__ == "__main__":
    for c in (sys.argv[1:] or POSTALES):
        if c in POSTALES:
            postal(c)
        else:
            print("POSTAL: %s no está en POSTALES, queda la vista de largada" % c)
