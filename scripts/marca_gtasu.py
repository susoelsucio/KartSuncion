#!/usr/bin/env python3
"""
KartSuncion - Logo e íconos del juego (bandera paraguaya + nombre).
Uso: python3 marca_gtasu.py RUTA/stk-code/data
Reemplaza gui/icons/logo.png y los íconos supertuxkart_*.png de la aplicación.
"""
import math, os, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

DATA = sys.argv[1]
NEGRITA = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
COND = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"
ROJO, BLANCO, AZUL = (213, 43, 30), (255, 255, 255), (0, 56, 168)
AMARILLO, VERDE = (255, 205, 0), (30, 130, 60)


def estrella(d, cx, cy, r, color):
    pts = []
    for k in range(10):
        ang = -math.pi / 2 + k * math.pi / 5
        rr = r if k % 2 == 0 else r * 0.42
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(pts, fill=color)


def emblema(d, cx, cy, r):
    """Escudo simplificado: estrella de mayo dentro de una corona verde."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=BLANCO, outline=(40, 40, 40), width=max(2, r // 18))
    d.ellipse([cx - r * 0.78, cy - r * 0.78, cx + r * 0.78, cy + r * 0.78], outline=VERDE, width=max(3, r // 7))
    estrella(d, cx, cy, r * 0.5, AMARILLO)


def bandera_ondulada(w, h, onda=10):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    for x in range(w):
        off = onda * math.sin(2 * math.pi * x / w * 1.3)
        for y in range(h):
            yy = y - off - onda
            if yy < 0 or yy >= h - 2 * onda:
                continue
            franja = int(3 * yy / (h - 2 * onda))
            c = (ROJO, BLANCO, AZUL)[min(2, franja)]
            sombra = 0.85 + 0.15 * math.cos(2 * math.pi * x / w * 1.3)
            px[x, y] = tuple(int(v * sombra) for v in c) + (255,)
    return img


def texto_con_borde(d, xy, texto, fuente, relleno, borde, ancho):
    d.text(xy, texto, font=fuente, fill=relleno, stroke_width=ancho, stroke_fill=borde)


def logo(tam=1024):
    img = Image.new("RGBA", (tam, tam), (0, 0, 0, 0))
    band = bandera_ondulada(int(tam * 0.92), int(tam * 0.42), onda=int(tam * 0.02))
    img.alpha_composite(band, (int(tam * 0.04), int(tam * 0.18)))
    d = ImageDraw.Draw(img)
    emblema(d, tam // 2, int(tam * 0.39), int(tam * 0.085))
    texto = "KartSuncion"
    tf = int(tam * 0.17)
    while True:  # que entre en el 92 % del ancho
        f = ImageFont.truetype(NEGRITA, tf)
        x0, y0, x1, y1 = d.textbbox((0, 0), texto, font=f, stroke_width=int(tam * 0.012))
        if x1 - x0 <= tam * 0.92:
            break
        tf -= 4
    sombra = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ds = ImageDraw.Draw(sombra)
    pos = ((tam - (x1 - x0)) / 2 - x0, tam * 0.60)
    texto_con_borde(ds, (pos[0] + tam * 0.01, pos[1] + tam * 0.012), texto, f, (0, 0, 0, 160), (0, 0, 0, 160), int(tam * 0.012))
    img.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(tam * 0.006)))
    d = ImageDraw.Draw(img)
    texto_con_borde(d, pos, texto, f, AMARILLO, (20, 20, 20), int(tam * 0.012))
    f2 = ImageFont.truetype(COND, int(tam * 0.058))
    sub = "¡Sobreviví al tráfico!"
    x0, y0, x1, y1 = d.textbbox((0, 0), sub, font=f2)
    texto_con_borde(d, ((tam - (x1 - x0)) / 2 - x0, tam * 0.82), sub, f2, BLANCO, (20, 20, 20), int(tam * 0.006))
    return img


def icono(tam):
    img = Image.new("RGBA", (tam, tam), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    r = tam * 0.12
    d.rounded_rectangle([0, 0, tam - 1, tam - 1], radius=r, fill=BLANCO)
    for k, c in enumerate((ROJO, BLANCO, AZUL)):
        y0 = tam * k / 3
        d.rectangle([0, y0, tam - 1, y0 + tam / 3], fill=c)
    mask = Image.new("L", (tam, tam), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, tam - 1, tam - 1], radius=r, fill=255)
    img.putalpha(mask)
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(NEGRITA, int(tam * 0.62))
    x0, y0, x1, y1 = d.textbbox((0, 0), "G", font=f)
    texto_con_borde(d, ((tam - (x1 - x0)) / 2 - x0, (tam - (y1 - y0)) / 2 - y0), "G", f, AMARILLO,
                    (20, 20, 20), max(1, tam // 28))
    return img


def main():
    lg = logo(1024).resize((512, 512), Image.LANCZOS)
    if not os.path.exists(os.path.join(os.path.dirname(__file__), "..", "logo", "logo-kartsuncion.png")):
        lg.save(os.path.join(DATA, "gui", "icons", "logo.png"))  # si no está el logo del director
    oficial = os.path.join(os.path.dirname(__file__), "..", "logo", "logo-kartsuncion.png")
    if os.path.exists(oficial):  # el ícono de la aplicación es el logo, centrado en un cuadrado
        lo = Image.open(oficial).convert("RGBA")
        lado = max(lo.size)
        cuad = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
        cuad.paste(lo, ((lado - lo.width) // 2, (lado - lo.height) // 2), lo)
        hacer = lambda t: cuad.resize((t, t), Image.LANCZOS)
    else:
        hacer = icono
    for t in (16, 32, 48, 64, 128, 256, 512, 1024):
        ruta = os.path.join(DATA, "supertuxkart_%d.png" % t)
        if os.path.exists(ruta):
            hacer(t).save(ruta)
    # íconos del ejecutable de Windows (.ico) y de la aplicación de Mac (.icns)
    if os.path.exists(oficial):
        hacer(256).save(os.path.join(DATA, "..", "tools", "windows_installer", "icon.ico"),
                        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
        hacer(1024).save(os.path.join(DATA, "supertuxkart.icns"))
    ruta = os.path.join(DATA, "supertuxkart_256.jpg")
    if os.path.exists(ruta):
        fondo = Image.new("RGBA", (256, 256), (255, 255, 255, 255))
        fondo.alpha_composite(hacer(256))
        fondo.convert("RGB").save(ruta)
    print("MARCA OK")


if __name__ == "__main__":
    main()
