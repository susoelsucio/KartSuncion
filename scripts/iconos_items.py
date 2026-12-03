#!/usr/bin/env python3
"""
KartSuncion - íconos propios de ítems (CC BY-SA 4.0), dibujados desde cero:

  gtasu_mango-icon.png   el mango (reemplaza la banana de SuperTuxKart en ayuda y carga)
  gtasu_cambio-icon.png  el ítem que cambia regalos por mangos y mangos por regalos
                         (reemplaza "swap-icon.png", que mostraba una banana)

Se dibujan a 512 px y se achican a 128 px para que los bordes queden suaves.
Uso: python3 scripts/iconos_items.py
"""
import math, os
from PIL import Image, ImageDraw, ImageFilter

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
DEST = os.path.join(RAIZ, "stk-code", "data", "gui", "icons")
G = 512  # tamaño de trabajo
BORDE = (35, 25, 20, 255)


def mango(tam, cx, cy, ang):
    """Mango verde y rojo, panzón, con la punta curvada, cabito y hoja. Devuelve una capa RGBA."""
    capa = Image.new("RGBA", (tam, tam), (0, 0, 0, 0))
    s = tam / 512
    # silueta: elipse deformada (más ancha abajo, punta curvada hacia un costado)
    pts = []
    for k in range(120):
        t = 2 * math.pi * k / 120
        x, y = 150 * math.cos(t), 190 * math.sin(t)
        if y > 0:
            x *= 1 + 0.18 * (y / 190)          # panza abajo
        x += 28 * (y / 190) ** 2 * (1 if y > 0 else 0.4)  # punta curvada
        pts.append((x, y))
    a = math.radians(ang)
    pol = [(cx + (x * math.cos(a) - y * math.sin(a)) * s, cy + (x * math.sin(a) + y * math.cos(a)) * s)
           for x, y in pts]
    # relleno con degradado: rojo arriba a la izquierda, amarillo al medio, verde abajo
    grad = Image.new("RGBA", (tam, tam))
    px = grad.load()
    for yy in range(tam):
        for xx in range(tam):
            f = min(1.0, max(0.0, ((yy - cy) + 0.6 * (xx - cx)) / (380 * s) + 0.5))
            if f < 0.5:
                c = tuple(int(a_ + (b_ - a_) * f * 2) for a_, b_ in zip((215, 45, 40), (245, 175, 40)))
            else:
                c = tuple(int(a_ + (b_ - a_) * (f - 0.5) * 2) for a_, b_ in zip((245, 175, 40), (95, 160, 45)))
            px[xx, yy] = c + (255,)
    mask = Image.new("L", (tam, tam), 0)
    ImageDraw.Draw(mask).polygon(pol, fill=255)
    capa.paste(grad, (0, 0), mask)
    d = ImageDraw.Draw(capa)
    # brillo
    bx, by = cx - 55 * s, cy - 75 * s
    brillo = Image.new("RGBA", (tam, tam), (0, 0, 0, 0))
    ImageDraw.Draw(brillo).ellipse([bx - 30 * s, by - 55 * s, bx + 30 * s, by + 55 * s], fill=(255, 255, 230, 140))
    brillo = brillo.filter(ImageFilter.GaussianBlur(10 * s))
    capa.alpha_composite(Image.composite(brillo, Image.new("RGBA", (tam, tam), (0, 0, 0, 0)), mask))
    d.line(pol + [pol[0]], fill=BORDE, width=max(2, int(12 * s)), joint="curve")
    # cabito y hoja (arriba, según la rotación)
    tx, ty = cx + (190 * math.sin(a)) * s * -1, cy - 190 * math.cos(a) * s
    d.line([(tx, ty + 10 * s), (tx + 8 * s, ty - 40 * s)], fill=(90, 60, 30), width=int(16 * s))
    hoja = [(tx + 8 * s, ty - 30 * s), (tx + 70 * s, ty - 95 * s), (tx + 150 * s, ty - 70 * s),
            (tx + 80 * s, ty - 10 * s)]
    d.polygon(hoja, fill=(60, 150, 50), outline=BORDE, width=max(2, int(9 * s)))
    d.line([(tx + 12 * s, ty - 30 * s), (tx + 140 * s, ty - 68 * s)], fill=(35, 100, 30), width=max(1, int(6 * s)))
    return capa


def regalo(tam, x0, y0, lado):
    """Caja de regalo celeste con cinta, en perspectiva simple (frente + tapa + costado)."""
    capa = Image.new("RGBA", (tam, tam), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    p = lado * 0.32  # profundidad
    frente = [(x0, y0 + p), (x0 + lado, y0 + p), (x0 + lado, y0 + p + lado), (x0, y0 + p + lado)]
    tapa = [(x0, y0 + p), (x0 + p, y0), (x0 + lado + p, y0), (x0 + lado, y0 + p)]
    costado = [(x0 + lado, y0 + p), (x0 + lado + p, y0), (x0 + lado + p, y0 + lado), (x0 + lado, y0 + p + lado)]
    w = 12
    d.polygon(frente, fill=(40, 190, 235), outline=BORDE, width=w)
    d.polygon(tapa, fill=(120, 225, 250), outline=BORDE, width=w)
    d.polygon(costado, fill=(25, 140, 190), outline=BORDE, width=w)
    cinta = (250, 250, 250)
    cw = lado * 0.17
    mx = x0 + lado / 2
    d.polygon([(mx - cw / 2, y0 + p), (mx + cw / 2, y0 + p), (mx + cw / 2, y0 + p + lado), (mx - cw / 2, y0 + p + lado)],
              fill=cinta, outline=BORDE, width=6)
    d.polygon([(mx - cw / 2, y0 + p), (mx + cw / 2, y0 + p), (mx + cw / 2 + p, y0), (mx - cw / 2 + p, y0)],
              fill=cinta, outline=BORDE, width=6)
    my = y0 + p / 2 + lado / 2
    d.polygon([(x0 + lado, my + p / 2 - cw / 2), (x0 + lado + p, my - p / 2 - cw / 2),
               (x0 + lado + p, my - p / 2 + cw / 2), (x0 + lado, my + p / 2 + cw / 2)], fill=cinta, outline=BORDE, width=6)
    # moño
    bx, by = mx + p / 2, y0 + p / 2
    for dx in (-1, 1):
        d.ellipse([bx + dx * lado * 0.2 - lado * 0.14, by - lado * 0.2, bx + dx * lado * 0.2 + lado * 0.14, by + lado * 0.02],
                  fill=cinta, outline=BORDE, width=8)
    d.ellipse([bx - lado * 0.07, by - lado * 0.1, bx + lado * 0.07, by + lado * 0.03], fill=cinta, outline=BORDE, width=8)
    return capa


def flecha_curva(d, cx, cy, r, a0, a1, color, ancho):
    """Arco con punta de flecha al final (ángulos en grados, sentido horario de PIL)."""
    d.arc([cx - r, cy - r, cx + r, cy + r], a0, a1, fill=BORDE, width=ancho + 14)
    d.arc([cx - r, cy - r, cx + r, cy + r], a0, a1, fill=color, width=ancho)
    a = math.radians(a1)
    px, py = cx + r * math.cos(a), cy + r * math.sin(a)
    tx, ty = -math.sin(a), math.cos(a)        # tangente (sentido de avance)
    nx, ny = math.cos(a), math.sin(a)         # normal
    L, W = ancho * 2.0, ancho * 1.6
    punta = [(px + tx * L, py + ty * L), (px + nx * W, py + ny * W), (px - nx * W, py - ny * W)]
    d.polygon(punta, fill=color, outline=BORDE, width=7)


def guardar(img, nombre):
    img = img.resize((128, 128), Image.LANCZOS)
    img.save(os.path.join(DEST, nombre))
    print("ICONO", nombre)


# mango solo
guardar(mango(G, 250, 285, 20), "gtasu_mango-icon.png")

# cambio: regalo arriba a la izquierda, mango abajo a la derecha, flechas que giran entre ambos
ico = Image.new("RGBA", (G, G), (0, 0, 0, 0))
ico.alpha_composite(regalo(G, 25, 30, 165))
m = mango(G, 250, 285, 25).resize((340, 340), Image.LANCZOS)
ico.alpha_composite(m, (185, 170))
d = ImageDraw.Draw(ico)
flecha_curva(d, 256, 256, 205, 300, 352, (255, 205, 40), 26)   # arriba a la derecha, va hacia el mango
flecha_curva(d, 256, 256, 205, 120, 172, (255, 205, 40), 26)   # abajo a la izquierda, vuelve al regalo
guardar(ico, "gtasu_cambio-icon.png")


# sopapa en la cara (v1.2): reemplaza "plungerface.png" de SuperTuxKart (mostraba al pingüino).
# Ventosa de goma roja vista desde adentro, con Kapi'yva sorprendida en el centro.
def sopapa_cara():
    T = 512
    img = Image.new("RGBA", (T, T), (0, 0, 0, 0))
    px = img.load()
    c = T / 2
    for y in range(T):
        for x in range(T):
            r = math.hypot(x - c, y - c) / c
            if r > 1.0:
                continue
            borde = max(0.0, min(1.0, (1.0 - r) / 0.04))              # borde suave
            luz = 0.25 + 0.75 * r ** 1.6                              # el fondo de la ventosa, más oscuro
            px[x, y] = (int(150 * luz + 20), int(25 * luz + 8), int(40 * luz + 12), int(235 * borde))
    d = ImageDraw.Draw(img)
    d.ellipse([c - 120, c - 120, c + 120, c + 120], fill=(205, 200, 190, 255))   # agujero luminoso
    k = (140, 95, 60, 255)
    d.rounded_rectangle([c - 75, c - 70, c + 75, c + 80], radius=45, fill=k)       # cabeza
    for s in (-1, 1):
        d.ellipse([c + s * 62 - 18, c - 92, c + s * 62 + 18, c - 58], fill=(95, 62, 40, 255))  # orejas
        d.ellipse([c + s * 34 - 14, c - 30, c + s * 34 + 14, c + 2], fill=(255, 255, 255, 255))  # ojos sorprendidos
        d.ellipse([c + s * 34 - 7, c - 20, c + s * 34 + 7, c - 6], fill=(15, 15, 15, 255))
    d.rounded_rectangle([c - 48, c + 20, c + 48, c + 84], radius=26, fill=(95, 62, 40, 255))  # hocico
    d.ellipse([c - 26, c + 30, c + 26, c + 48], fill=(40, 30, 25, 255))           # nariz
    d.ellipse([c - 12, c + 56, c + 12, c + 76], fill=(60, 20, 20, 255))           # boca abierta
    d.rectangle([c + 70, c - 10, c + 250, c + 10], fill=(150, 100, 50, 255))      # palo de la sopapa
    return img


sopapa_cara().save(os.path.join(RAIZ, "stk-assets", "textures", "gtasu_sopapa.png"))
print("TEXTURA gtasu_sopapa.png")
