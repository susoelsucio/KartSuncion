#!/usr/bin/env python3
"""
KartSuncion - Texturas del Mercado 4 (pista "a escala de juguete": todo es gigante).

Uso: python3 texturas_mercado.py CARPETA_PISTA

Genera: piso de cemento, lonas (naranja, azul, verde), chapa, paredes de puestos
cargadas de mercadería (ropa, ropa interior, zapatos, juguetes, electrónica, comida,
frutas, yuyos, plásticos, hamacas), frentes de mostrador, carteles de los puestos,
cosas colgadas (con transparencia), banderines y el arco de entrada.
Todo dibujado por código (sin fotos de terceros).
"""
import math, os, random, sys
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FUENTE = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"
VIVOS = [(220, 40, 40), (240, 200, 30), (40, 110, 200), (30, 160, 80), (240, 120, 30), (200, 60, 160),
         (250, 250, 250), (30, 30, 30), (120, 60, 200), (0, 180, 190), (250, 150, 180), (140, 90, 50)]


def osc(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def fuente(t):
    return ImageFont.truetype(FUENTE, t)


def ruido(img, fuerza=18):
    n = Image.effect_noise(img.size, fuerza).convert("L").filter(ImageFilter.GaussianBlur(1.0))
    return Image.blend(img.convert("RGB"), Image.merge("RGB", (n, n, n)), 0.12)


# ------------------------------------------------------------------ superficies
def piso():
    img = Image.new("RGB", (512, 512), (150, 146, 138))
    img = ruido(img, 30)
    d = ImageDraw.Draw(img)
    for _ in range(25):  # manchas (agua, aceite, jugo de fruta)
        x, y, r = random.randrange(512), random.randrange(512), random.randint(10, 50)
        d.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.6], fill=osc((150, 146, 138), random.uniform(0.75, 0.92)))
    for _ in range(6):  # grietas
        x, y = random.randrange(512), random.randrange(512)
        for _ in range(12):
            nx, ny = x + random.randint(-25, 25), y + random.randint(-25, 25)
            d.line([(x, y), (nx, ny)], fill=(95, 92, 88), width=2); x, y = nx, ny
    for k in (0, 256):  # juntas de las losas
        d.line([(k, 0), (k, 511)], fill=(110, 106, 100), width=3)
        d.line([(0, k), (511, k)], fill=(110, 106, 100), width=3)
    for _ in range(30):  # papelitos y cáscaras
        x, y = random.randrange(512), random.randrange(512)
        d.rectangle([x, y, x + random.randint(3, 9), y + random.randint(2, 6)], fill=random.choice(VIVOS))
    return img


def lona(color):
    img = Image.new("RGB", (256, 256), color)
    d = ImageDraw.Draw(img)
    for k in range(0, 256, 32):  # pliegues
        for j in range(16):
            d.line([(k + j, 0), (k + j, 255)], fill=osc(color, 0.85 + 0.15 * math.sin(j / 16 * math.pi)))
    d.rectangle([0, 0, 255, 8], fill=osc(color, 0.6))  # dobladillo con ojales
    for x in range(10, 256, 40):
        d.ellipse([x, 1, x + 6, 7], fill=(200, 200, 200))
    for _ in range(8):  # parches y manchas de agua
        x, y = random.randrange(256), random.randrange(256)
        d.rectangle([x, y, x + random.randint(10, 30), y + random.randint(10, 30)], fill=osc(color, random.uniform(0.7, 1.15)))
    return img


def chapa():
    img = Image.new("RGB", (256, 256), (150, 150, 145))
    d = ImageDraw.Draw(img)
    for x in range(256):
        v = 0.8 + 0.2 * math.sin(x / 256 * 2 * math.pi * 8)
        d.line([(x, 0), (x, 255)], fill=osc((160, 158, 150), v))
    for _ in range(14):  # óxido
        x, y, r = random.randrange(256), random.randrange(256), random.randint(4, 20)
        d.ellipse([x - r, y - r, x + r, y + r], fill=random.choice([(140, 80, 40), (120, 65, 30), (165, 100, 55)]))
    return img.filter(ImageFilter.GaussianBlur(0.6))


def madera():
    img = Image.new("RGB", (256, 256), (150, 105, 60))
    d = ImageDraw.Draw(img)
    for y in range(0, 256, 32):
        d.rectangle([0, y, 255, y + 29], fill=osc((150, 105, 60), random.uniform(0.8, 1.1)))
        for _ in range(6):
            yy = y + random.randint(3, 26)
            d.line([(0, yy), (255, yy + random.randint(-4, 4))], fill=osc((150, 105, 60), 0.7), width=1)
    return img


# ------------------------------------------------------------------ mercadería (paredes 512x512)
def estante(d, y, color=(110, 80, 50)):
    d.rectangle([0, y, 511, y + 8], fill=color)


def pared_ropa():
    img = Image.new("RGB", (512, 512), (90, 70, 60)); d = ImageDraw.Draw(img)
    for fila in (20, 270):
        d.line([(0, fila), (511, fila)], fill=(200, 200, 200), width=4)
        x = 4
        while x < 500:
            c = random.choice(VIVOS); w = random.randint(34, 52)
            d.line([(x + w / 2, fila), (x + w / 2, fila + 14)], fill=(220, 220, 220), width=2)
            d.polygon([(x, fila + 26), (x + w * 0.3, fila + 14), (x + w * 0.7, fila + 14), (x + w, fila + 26),
                       (x + w - 6, fila + 40), (x + w - 8, fila + 170), (x + 8, fila + 170), (x + 6, fila + 40)], fill=c,
                      outline=osc(c, 0.6))
            if random.random() < 0.4:  # estampado / número de camiseta
                d.text((x + w * 0.25, fila + 80), random.choice("0123456789"), font=fuente(22), fill=osc(c, 0.4))
            if random.random() < 0.3:
                d.rectangle([x + 8, fila + 120, x + w - 8, fila + 128], fill=(250, 250, 250))
            x += w - 6
    return img


def pared_interior():
    img = Image.new("RGB", (512, 512), (240, 200, 210)); d = ImageDraw.Draw(img)
    for fila in range(10, 512, 125):
        d.line([(0, fila), (511, fila)], fill=(120, 120, 120), width=3)
        x = 5
        while x < 495:
            c = random.choice([(230, 40, 90), (250, 250, 250), (20, 20, 20), (250, 150, 190), (140, 30, 160), (200, 0, 30), (240, 220, 190)])
            if random.random() < 0.5:  # corpiño
                d.line([(x + 5, fila), (x + 12, fila + 25)], fill=c, width=3)
                d.line([(x + 45, fila), (x + 38, fila + 25)], fill=c, width=3)
                d.pieslice([x, fila + 15, x + 26, fila + 55], 0, 180, fill=c)
                d.pieslice([x + 24, fila + 15, x + 50, fila + 55], 0, 180, fill=c)
                x += 56
            else:  # bombacha / calzoncillo
                d.polygon([(x, fila + 15), (x + 44, fila + 15), (x + 34, fila + 60), (x + 22, fila + 70), (x + 10, fila + 60)], fill=c,
                          outline=osc(c, 0.6))
                x += 50
        d.text((10, fila + 80), random.choice(["3 x 20.000", "OFERTA", "PROMO", "2 x 15.000"]), font=fuente(26), fill=(180, 0, 60))
    return img


def pared_zapatos():
    img = Image.new("RGB", (512, 512), (230, 225, 215)); d = ImageDraw.Draw(img)
    for y in range(0, 512, 64):
        estante(d, y + 54, (160, 160, 165))
        x = 4
        while x < 490:
            c = random.choice(VIVOS + [(40, 30, 25), (120, 70, 40)])
            d.polygon([(x, y + 54), (x + 6, y + 30), (x + 22, y + 26), (x + 30, y + 40), (x + 52, y + 46), (x + 54, y + 54)],
                      fill=c, outline=osc(c, 0.5))
            d.line([(x, y + 52), (x + 54, y + 52)], fill=(250, 250, 250) if random.random() < 0.6 else (30, 30, 30), width=3)
            x += 60
    return img


def pared_juguetes():
    img = Image.new("RGB", (512, 512), (250, 230, 120)); d = ImageDraw.Draw(img)
    for y in range(0, 512, 102):
        estante(d, y + 94)
        x = 4
        while x < 490:
            t = random.random(); c = random.choice(VIVOS)
            if t < 0.35:  # caja de juguete con ventanita
                w = random.randint(40, 70); h = random.randint(50, 85)
                d.rectangle([x, y + 94 - h, x + w, y + 94], fill=c, outline=osc(c, 0.5), width=2)
                d.rectangle([x + 6, y + 100 - h, x + w - 6, y + 80], fill=(200, 230, 250))
                d.ellipse([x + w / 2 - 8, y + 110 - h, x + w / 2 + 8, y + 126 - h], fill=(240, 200, 160))
            elif t < 0.6:  # pelota
                w = random.randint(36, 56)
                d.ellipse([x, y + 94 - w, x + w, y + 94], fill=c, outline=(30, 30, 30), width=2)
                d.arc([x + 4, y + 98 - w, x + w - 4, y + 90], 200, 340, fill=(250, 250, 250), width=3)
            elif t < 0.8:  # muñeca / peluche
                w = 34
                d.ellipse([x + 5, y + 30, x + 29, y + 54], fill=(240, 200, 160))
                d.rectangle([x, y + 54, x + 34, y + 94], fill=c)
                d.ellipse([x + 3, y + 26, x + 31, y + 40], fill=random.choice([(240, 210, 60), (60, 40, 20), (200, 80, 30)]))
            else:  # autitos de juguete (¡como vos!)
                w = 50
                d.rectangle([x, y + 74, x + 50, y + 88], fill=c)
                d.rectangle([x + 10, y + 64, x + 38, y + 76], fill=osc(c, 0.8))
                for wx in (x + 10, x + 40):
                    d.ellipse([wx - 6, y + 84, wx + 6, y + 96], fill=(20, 20, 20))
            x += w + random.randint(4, 10)
    return img


def pared_electronica():
    img = Image.new("RGB", (512, 512), (30, 30, 40)); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 511, 60], fill=(10, 10, 10))
    d.text((10, 8), random.choice(["FUNDAS - CARGADORES - AURICULARES", "CELULARES LIBRES - SERVICE"]), font=fuente(30), fill=(0, 255, 140))
    for y in range(70, 512, 74):
        estante(d, y + 66, (180, 180, 190))
        x = 6
        while x < 490:
            t = random.random()
            if t < 0.5:  # celular / funda en blíster
                d.rectangle([x, y, x + 36, y + 64], fill=(230, 230, 235))
                d.rounded_rectangle([x + 6, y + 6, x + 30, y + 58], 5, fill=random.choice(VIVOS))
                d.rectangle([x + 9, y + 12, x + 27, y + 46], fill=random.choice([(20, 20, 30), (60, 140, 220)]))
                x += 42
            elif t < 0.75:  # auriculares
                d.arc([x, y + 6, x + 44, y + 50], 180, 360, fill=random.choice(VIVOS), width=5)
                d.ellipse([x - 4, y + 26, x + 12, y + 50], fill=(20, 20, 20)); d.ellipse([x + 32, y + 26, x + 48, y + 50], fill=(20, 20, 20))
                x += 54
            else:  # cargadores / cables enrollados
                for k in range(3):
                    d.ellipse([x + k * 6, y + 20 + k * 4, x + 30 + k * 6, y + 50 + k * 4], outline=random.choice(VIVOS), width=3)
                x += 50
    return img


def pared_comida():
    img = Image.new("RGB", (512, 512), (250, 245, 230)); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 511, 150], fill=(250, 250, 250))
    menu = ["MENÚ DEL DÍA", "Vorí vorí ....... 15.000", "Sopa paraguaya .. 5.000", "Mbejú ........... 6.000",
            "Chipa guasu ..... 7.000", "Pastel mandi'o .. 3.000"]
    for k, t in enumerate(menu):
        d.text((14, 6 + k * 24), t, font=fuente(22 if k else 26), fill=(180, 20, 20) if k == 0 else (30, 30, 30))
    for y in (170, 340):
        estante(d, y + 160, (200, 200, 200))
        x = 10
        while x < 480:
            if random.random() < 0.5:  # olla grande
                d.rectangle([x, y + 70, x + 90, y + 160], fill=(170, 170, 175), outline=(90, 90, 95), width=3)
                d.ellipse([x - 4, y + 60, x + 94, y + 82], fill=(210, 160, 60))
                x += 100
            else:  # canasto de chipa
                d.ellipse([x, y + 110, x + 90, y + 160], fill=(170, 125, 70))
                for k in range(6):
                    cx, cy = x + 15 + (k % 3) * 28, y + 112 - (k // 3) * 16
                    d.ellipse([cx - 14, cy - 9, cx + 14, cy + 9], fill=(214, 160, 70), outline=(160, 100, 40), width=2)
                    d.ellipse([cx - 5, cy - 3, cx + 5, cy + 3], fill=(170, 125, 70))
                x += 100
    return img


def pared_frutas():
    img = Image.new("RGB", (512, 512), (120, 85, 55)); d = ImageDraw.Draw(img)
    for y in range(0, 512, 128):
        estante(d, y + 120)
        for k in range(4):
            x0 = k * 128 + 4
            c = random.choice([(240, 140, 20), (220, 30, 40), (250, 220, 40), (60, 150, 40), (130, 200, 60), (120, 40, 110)])
            d.polygon([(x0, y + 120), (x0 + 120, y + 120), (x0 + 110, y + 70), (x0 + 10, y + 70)], fill=(140, 100, 60))  # cajón
            for _ in range(34):  # pila de frutas
                fx, fy = x0 + random.randint(10, 106), y + random.randint(30, 80)
                r = random.randint(8, 13)
                d.ellipse([fx - r, fy - r, fx + r, fy + r], fill=osc(c, random.uniform(0.8, 1.15)), outline=osc(c, 0.6))
            d.rectangle([x0 + 30, y + 90, x0 + 92, y + 112], fill=(250, 250, 250))
            d.text((x0 + 34, y + 91), random.choice(["5.000", "3x10", "10.000", "kilo 4"]), font=fuente(16), fill=(20, 20, 20))
    return img


def pared_yuyos():
    img = Image.new("RGB", (512, 512), (90, 70, 50)); d = ImageDraw.Draw(img)
    for fila in (10, 180):
        d.line([(0, fila), (511, fila)], fill=(60, 50, 40), width=4)
        for x in range(8, 500, 28):  # atados de yuyo colgados
            c = random.choice([(60, 140, 50), (90, 170, 60), (120, 150, 70), (40, 110, 40)])
            d.polygon([(x, fila), (x + 22, fila), (x + 30, fila + 120), (x - 8, fila + 120)], fill=c, outline=osc(c, 0.6))
            d.rectangle([x + 4, fila + 8, x + 18, fila + 16], fill=(220, 190, 120))
    estante(d, 380)
    for x in range(10, 500, 62):  # guampas y termos
        c = random.choice([(120, 70, 35), (30, 110, 60), (200, 40, 40), (40, 80, 160)])
        d.rectangle([x, 320, x + 26, 380], fill=c)
        d.rectangle([x + 34, 300, x + 54, 380], fill=random.choice([(230, 230, 230), (40, 80, 160), (200, 40, 40)]))
    d.text((10, 410), "REMEDIO YUYO PARA TU TERERÉ", font=fuente(30), fill=(240, 255, 200))
    d.text((10, 450), "Menta'i - Burrito - Kokû", font=fuente(26), fill=(200, 230, 160))
    return img


def pared_plasticos():
    img = Image.new("RGB", (512, 512), (235, 235, 235)); d = ImageDraw.Draw(img)
    for y in range(0, 512, 128):
        estante(d, y + 120, (150, 150, 155))
        x = 4
        while x < 480:
            c = random.choice([(230, 40, 40), (40, 120, 220), (40, 180, 90), (250, 210, 30), (250, 130, 180), (140, 80, 200)])
            if random.random() < 0.5:  # baldes apilados
                for k in range(3):
                    d.polygon([(x, y + 120 - k * 26), (x + 60, y + 120 - k * 26), (x + 68, y + 80 - k * 26), (x - 8, y + 80 - k * 26)],
                              fill=osc(c, 1 - 0.1 * k), outline=osc(c, 0.6))
            else:  # palanganas
                for k in range(4):
                    d.ellipse([x - 6, y + 96 - k * 16, x + 66, y + 120 - k * 16], fill=osc(c, 1 - 0.08 * k), outline=osc(c, 0.6))
            x += 80
    return img


def pared_hamacas():
    img = Image.new("RGB", (512, 512), (110, 80, 60)); d = ImageDraw.Draw(img)
    for k in range(5):  # hamacas y ponchos de colores con franjas
        x0 = k * 104
        base = random.choice(VIVOS[:6])
        for y in range(0, 512, 12):
            d.rectangle([x0 + 4, y, x0 + 98, y + 11], fill=random.choice([base, osc(base, 0.7), (250, 250, 250), random.choice(VIVOS)]) if y % 48 < 24 else base)
        for y in range(470, 512, 6):
            d.line([(x0 + 4, y), (x0 + 98, y)], fill=(250, 240, 220))
    return img


PAREDES = [("ropa", pared_ropa), ("interior", pared_interior), ("zapatos", pared_zapatos),
           ("juguetes", pared_juguetes), ("electronica", pared_electronica), ("comida", pared_comida),
           ("frutas", pared_frutas), ("yuyos", pared_yuyos), ("plasticos", pared_plasticos), ("hamacas", pared_hamacas)]

# carteles de puestos (rubro -> pared)
PUESTOS = [
    ("CALZADOS ÑA CHELA", "Talles del 20 al 45", "zapatos", (30, 30, 30), (255, 210, 0)),
    ("CELULARES Y ACCESORIOS", "Liberamos tu celu al toque", "electronica", (10, 40, 120), (255, 255, 255)),
    ("ROPA INTERIOR", "Bombachas - Corpiños - Medias", "interior", (230, 60, 140), (255, 255, 255)),
    ("JUGUETERÍA EL POMBERO", "Todo para los gurises", "juguetes", (250, 200, 0), (200, 20, 20)),
    ("COMEDOR ÑA FIDELINA", "Vorí vorí - Mbejú - Sopa", "comida", (200, 30, 30), (255, 240, 200)),
    ("FRUTAS Y VERDURAS", "Mango, mamón, banana, aguacate", "frutas", (30, 130, 50), (255, 255, 255)),
    ("YUYOS DON RAMÓN", "Remedio yuyo - Guampas - Termos", "yuyos", (40, 100, 40), (240, 255, 200)),
    ("TODO A 10.000", "Plásticos - Bazar - Cotillón", "plasticos", (250, 120, 20), (255, 255, 255)),
    ("ROPA AMERICANA", "Camisetas de fútbol", "ropa", (200, 20, 30), (255, 255, 255)),
    ("HAMACAS Y AO PO'I", "Artesanía paraguaya", "hamacas", (120, 60, 30), (255, 230, 150)),
    ("ELECTRÓNICA CDE EXPRESS", "Traído directo de Ciudad del Este", "electronica", (0, 0, 0), (0, 255, 140)),
    ("CHIPERÍA LA BENDICIÓN", "Chipa caliente - Chipa so'o", "comida", (230, 170, 40), (90, 40, 10)),
    ("TIENDA LA ECONÓMICA", "Ropa para toda la familia", "ropa", (40, 80, 160), (255, 255, 0)),
    ("ZAPATILLAS EL PIQUE", "Para correr el colectivo", "zapatos", (240, 240, 240), (20, 20, 20)),
]


def cartel(rubro, sub, fondo, letras):
    img = Image.new("RGB", (512, 128), fondo); d = ImageDraw.Draw(img)
    d.rectangle([3, 3, 508, 124], outline=osc(fondo, 0.6), width=6)

    def ajustar(texto, tam, ancho):
        while tam > 10:
            f = fuente(tam); x0, y0, x1, y1 = d.textbbox((0, 0), texto, font=f)
            if x1 - x0 <= ancho:
                return f, (x0, y0, x1, y1)
            tam -= 2
        return f, d.textbbox((0, 0), texto, font=f)
    f, (x0, y0, x1, y1) = ajustar(rubro, 60, 480)
    d.text(((512 - (x1 - x0)) / 2 - x0, 14 - y0), rubro, font=f, fill=letras, stroke_width=2, stroke_fill=osc(fondo, 0.5))
    f, (x0, y0, x1, y1) = ajustar(sub, 26, 470)
    d.text(((512 - (x1 - x0)) / 2 - x0, 88 - y0), sub, font=f, fill=letras)
    return img


def frente_mostrador():
    """Frente de los mostradores: cajones, bolsas de arpillera y cajas de cartón."""
    img = Image.new("RGB", (512, 256), (120, 90, 60)); d = ImageDraw.Draw(img)
    x = 0
    while x < 512:
        t = random.random(); w = random.randint(60, 120)
        if t < 0.4:  # caja de cartón
            d.rectangle([x, 40, x + w, 255], fill=(190, 150, 100), outline=(120, 90, 60), width=3)
            d.line([(x, 90), (x + w, 90)], fill=(160, 120, 80), width=4)
            d.text((x + 8, 120), random.choice(["FRÁGIL", "MADE IN", "CDE", "ESTE LADO ↑"]), font=fuente(16), fill=(60, 40, 20))
        elif t < 0.7:  # bolsa de arpillera
            d.ellipse([x, 60, x + w, 255], fill=(200, 180, 130), outline=(140, 120, 80), width=3)
            d.text((x + 10, 140), random.choice(["MANDI'O", "YERBA", "POROTO", "AZÚCAR"]), font=fuente(16), fill=(80, 60, 30))
        else:  # cajón de frutas
            d.rectangle([x, 120, x + w, 255], fill=(150, 105, 60), outline=(90, 60, 30), width=3)
            c = random.choice([(240, 140, 20), (220, 30, 40), (250, 220, 40), (60, 150, 40)])
            for _ in range(14):
                fx, fy = x + random.randint(8, w - 8), random.randint(100, 135)
                d.ellipse([fx - 10, fy - 10, fx + 10, fy + 10], fill=c, outline=osc(c, 0.6))
        x += w
    return img


# ------------------------------------------------------------------ colgantes (RGBA, recortados)
def colgante_ropa():
    img = Image.new("RGBA", (512, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.line([(0, 4), (511, 4)], fill=(60, 60, 60, 255), width=4)
    x = 2
    while x < 490:
        c = random.choice(VIVOS) + (255,); w = random.randint(40, 60); h = random.randint(140, 240)
        d.line([(x + w / 2, 4), (x + w / 2, 18)], fill=(200, 200, 200, 255), width=2)
        d.polygon([(x, 30), (x + w * 0.3, 18), (x + w * 0.7, 18), (x + w, 30), (x + w - 5, 44), (x + w - 6, h), (x + 6, h), (x + 5, 44)],
                  fill=c, outline=osc(c[:3], 0.6) + (255,))
        x += w + random.randint(0, 6)
    return img


def colgante_interior():
    img = Image.new("RGBA", (512, 128), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.line([(0, 4), (511, 4)], fill=(60, 60, 60, 255), width=3)
    x = 4
    while x < 480:
        c = random.choice([(230, 40, 90), (250, 250, 250), (20, 20, 20), (250, 150, 190), (140, 30, 160), (200, 0, 30)]) + (255,)
        if random.random() < 0.5:
            d.line([(x + 6, 4), (x + 12, 40)], fill=c, width=4); d.line([(x + 54, 4), (x + 48, 40)], fill=c, width=4)
            d.pieslice([x, 26, x + 30, 76], 0, 180, fill=c); d.pieslice([x + 30, 26, x + 60, 76], 0, 180, fill=c)
            x += 66
        else:
            d.line([(x + 25, 4), (x + 25, 20)], fill=(200, 200, 200, 255), width=2)
            d.polygon([(x, 20), (x + 50, 20), (x + 38, 80), (x + 25, 92), (x + 12, 80)], fill=c, outline=osc(c[:3], 0.6) + (255,))
            x += 58
    return img


def colgante_zapatos():
    img = Image.new("RGBA", (512, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.line([(0, 4), (511, 4)], fill=(60, 60, 60, 255), width=4)
    for x in range(10, 500, 64):  # zapatillas colgadas de los cordones
        c = random.choice(VIVOS) + (255,)
        y = random.randint(60, 140)
        d.line([(x + 20, 4), (x + 20, y)], fill=(250, 250, 250, 255), width=2)
        d.polygon([(x, y + 50), (x + 4, y + 10), (x + 22, y), (x + 30, y + 26), (x + 54, y + 34), (x + 56, y + 50)], fill=c,
                  outline=osc(c[:3], 0.5) + (255,))
        d.line([(x, y + 48), (x + 56, y + 48)], fill=(250, 250, 250, 255), width=4)
    return img


def colgante_bolsas():
    img = Image.new("RGBA", (512, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.line([(0, 4), (511, 4)], fill=(60, 60, 60, 255), width=4)
    x = 4
    while x < 470:  # mochilas, carteras y bolsas
        c = random.choice(VIVOS) + (255,); w = random.randint(50, 80); h = random.randint(70, 120); y = random.randint(30, 90)
        d.arc([x + 10, 4, x + w - 10, y + 20], 180, 360, fill=osc(c[:3], 0.7) + (255,), width=4)
        d.line([(x + 12, 4), (x + 12, y + 10)], fill=osc(c[:3], 0.7) + (255,), width=3)
        d.line([(x + w - 12, 4), (x + w - 12, y + 10)], fill=osc(c[:3], 0.7) + (255,), width=3)
        d.rounded_rectangle([x, y + 10, x + w, y + 10 + h], 10, fill=c, outline=osc(c[:3], 0.5) + (255,), width=2)
        d.rectangle([x + 8, y + 40, x + w - 8, y + 48], fill=(230, 230, 230, 255))
        x += w + random.randint(4, 12)
    return img


def banderines():
    """Banderines tricolor (rojo, blanco, azul) en un hilo."""
    img = Image.new("RGBA", (512, 64), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.line([(0, 3), (511, 3)], fill=(240, 240, 240, 255), width=3)
    cols = [(213, 43, 30, 255), (255, 255, 255, 255), (0, 56, 168, 255)]
    for k, x in enumerate(range(0, 512, 32)):
        d.polygon([(x + 2, 4), (x + 30, 4), (x + 16, 58)], fill=cols[k % 3], outline=(80, 80, 80, 255))
    return img


def foco():
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    for r in range(30, 0, -3):
        d.ellipse([32 - r, 32 - r, 32 + r, 32 + r], fill=(255, 245, 200, int(255 * (1 - r / 32) ** 0.6)))
    return img


def arco():
    img = Image.new("RGB", (1024, 256), (0, 56, 168)); d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1023, 40], fill=(213, 43, 30)); d.rectangle([0, 216, 1023, 255], fill=(213, 43, 30))
    d.rectangle([0, 40, 1023, 52], fill=(255, 255, 255)); d.rectangle([0, 204, 1023, 216], fill=(255, 255, 255))
    t = "MERCADO 4"
    f = fuente(130); x0, y0, x1, y1 = d.textbbox((0, 0), t, font=f)
    d.text(((1024 - (x1 - x0)) / 2 - x0, 60 - y0), t, font=f, fill=(255, 255, 255), stroke_width=4, stroke_fill=(0, 30, 90))
    t2 = "¡Hay de todo, casera! - Mercado Municipal Nº 4"
    f = fuente(26); x0, y0, x1, y1 = d.textbbox((0, 0), t2, font=f)
    d.text(((1024 - (x1 - x0)) / 2 - x0, 8 - y0), t2, font=f, fill=(255, 255, 255))
    return img


def main():
    salida = sys.argv[1]
    os.makedirs(salida, exist_ok=True)
    random.seed(44)
    g = lambda img, n: img.save(os.path.join(salida, n))
    g(piso(), "gtasu_m_piso.png")
    g(lona((235, 110, 25)), "gtasu_m_lona_naranja.png")
    g(lona((40, 90, 180)), "gtasu_m_lona_azul.png")
    g(lona((40, 140, 70)), "gtasu_m_lona_verde.png")
    g(lona((210, 200, 180)), "gtasu_m_lona_cruda.png")
    g(chapa(), "gtasu_m_chapa.png")
    g(madera(), "gtasu_m_madera.png")
    for nombre, fn in PAREDES:
        g(fn(), "gtasu_m_pared_%s.png" % nombre)
    for k, (rubro, sub, pared, fondo, letras) in enumerate(PUESTOS):
        g(cartel(rubro, sub, fondo, letras), "gtasu_m_cartel_%d.png" % k)
    for k in range(3):
        g(frente_mostrador(), "gtasu_m_mostrador_%d.png" % k)
    g(colgante_ropa(), "gtasu_m_colg_ropa.png")
    g(colgante_interior(), "gtasu_m_colg_interior.png")
    g(colgante_zapatos(), "gtasu_m_colg_zapatos.png")
    g(colgante_bolsas(), "gtasu_m_colg_bolsas.png")
    g(banderines(), "gtasu_m_banderines.png")
    g(foco(), "gtasu_m_foco.png")
    g(arco(), "gtasu_m_arco.png")
    print("TEXTURAS MERCADO: %d paredes, %d carteles -> %s" % (len(PAREDES), len(PUESTOS), salida))


if __name__ == "__main__":
    main()
