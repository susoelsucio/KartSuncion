#!/usr/bin/env python3
"""
KartSuncion - Genera las texturas propias del juego (fachadas, carteles, agua...).

Uso:
  python3 texturas_gtasu.py CARPETA_SALIDA [--calles "Calle 1" "Calle 2" ...]

Escala: 85 píxeles = 1 metro. Las fachadas miden 12 m x 3 m (1024 x 256 px),
divididas en 3 "módulos" de 4 m (puerta, garaje, ventana con reja, despensa...).
"""
import argparse, os, random, re, unicodedata
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import realce  # v1.1: grano fotográfico, mugre, sombras y relieve

_salientes = []  # (x0, y, x1) de alféizares, balcones y toldos: llevan sombra debajo

PX = 85  # píxeles por metro
FUENTE = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"

# Colores típicos de revoque pintado en Asunción
COLORES = [(236, 231, 219), (232, 216, 172), (205, 122, 92), (229, 196, 108),
           (160, 197, 212), (226, 166, 140), (172, 196, 156), (217, 162, 170)]
TOLDOS = [(200, 40, 40), (30, 110, 60), (230, 150, 30), (40, 80, 160), (240, 240, 240)]


def ruido(img, fuerza=14, semilla=0):
    """Revoque irregular: ruido + manchas de humedad abajo."""
    random.seed(semilla)
    w, h = img.size
    n = Image.effect_noise((w, h), fuerza).convert("L")
    n = n.filter(ImageFilter.GaussianBlur(0.8))
    base = img.convert("RGB")
    gris = Image.merge("RGB", (n, n, n))
    return Image.blend(base, Image.composite(base, gris, Image.new("L", (w, h), 200)), 0.25)


def oscurecer(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


def reja(d, x0, y0, x1, y1, paso=12):
    """Rejas de hierro negras (en Asunción casi todas las ventanas las tienen)."""
    for x in range(x0, x1, paso):
        d.line([(x, y0), (x, y1)], fill=(25, 25, 25), width=3)
    for y in (y0 + 6, (y0 + y1) // 2, y1 - 6):
        d.line([(x0, y), (x1, y)], fill=(25, 25, 25), width=3)


def ventana(d, cx, y0, ancho, alto, con_reja=True, color_marco=(240, 240, 240)):
    x0, x1 = cx - ancho // 2, cx + ancho // 2
    d.rectangle([x0 - 6, y0 - 6, x1 + 6, y0 + alto + 10], fill=color_marco)
    realce.vidrio(d, x0, y0, x1, y0 + alto, semilla=random.randint(0, 9999))
    d.rectangle([x0, y0, x1, y0 + 7], fill=(30, 32, 35))   # sombra del dintel sobre el vidrio
    d.line([(cx, y0), (cx, y0 + alto)], fill=color_marco, width=4)
    d.rectangle([x0 - 10, y0 + alto + 6, x1 + 10, y0 + alto + 14], fill=oscurecer(color_marco, 0.92))  # alféizar
    _salientes.append((x0 - 10, y0 + alto + 14, x1 + 10))
    if con_reja:
        reja(d, x0 - 4, y0 - 4, x1 + 4, y0 + alto + 4)


def aire_acondicionado(d, cx, y):
    """Equipo split colgado de la pared: infaltable en Asunción."""
    d.rectangle([cx - 38, y, cx + 38, y + 48], fill=(225, 225, 222), outline=(150, 150, 150), width=2)
    d.ellipse([cx - 16, y + 8, cx + 16, y + 40], fill=(120, 120, 120))
    d.line([(cx + 30, y + 48), (cx + 30, y + 110)], fill=(240, 240, 240), width=3)


def modulo_pb(d, x0, color, tipo):
    """Un módulo de 4 m de planta baja."""
    cx = x0 + 2 * PX
    piso = 256
    if tipo == "puerta":
        d.rectangle([cx - 50, piso - 190, cx + 50, piso - 14], fill=random.choice([(110, 70, 40), (60, 40, 30), (40, 60, 90)]))
        d.rectangle([cx - 54, piso - 194, cx + 54, piso - 190], fill=(230, 230, 230))
        d.ellipse([cx + 30, piso - 105, cx + 38, piso - 97], fill=(210, 180, 60))
        reja(d, cx - 58, piso - 198, cx + 58, piso - 14, paso=14)  # portón de rejas
    elif tipo == "garaje":  # v1.2: persiana metálica de verdad, pintada, con candado y aviso
        img = d._image
        x1 = x0 + 4 * PX - 22
        tinte = random.choice([(150, 152, 155), (90, 125, 95), (80, 105, 150), (200, 190, 160), (160, 70, 55)])
        p = realce.metal("painted_metal_shutter", x1 - (x0 + 22), 186, 260, tinte, oxido=0.4,
                         semilla=random.randint(0, 9999))
        img.paste(p, (x0 + 22, piso - 200))
        d.rectangle([x0 + 18, piso - 206, x1 + 4, piso - 198], fill=(70, 72, 76))           # cajón de la persiana
        d.rectangle([x0 + 22, piso - 18, x1, piso - 14], fill=(50, 50, 52))                 # zócalo de la persiana
        d.rectangle([cx - 6, piso - 30, cx + 6, piso - 18], fill=(200, 170, 60))             # candado
        if random.random() < 0.6:
            aviso = random.choice(["NO ESTACIONAR", "GARAJE", "SALIDA DE VEHÍCULOS"])
            f = ImageFont.truetype(FUENTE, 20)
            x_0, y_0, x_1, y_1 = d.textbbox((0, 0), aviso, font=f)
            d.text((cx - (x_1 - x_0) / 2 - x_0, piso - 120), aviso, font=f, fill=(250, 250, 250),
                   stroke_width=2, stroke_fill=(170, 25, 25))
    elif tipo == "porton_chapa":  # portón de chapa acanalada, con algo de óxido
        img = d._image
        x1 = x0 + 4 * PX - 30
        tinte = random.choice([(170, 172, 170), (120, 140, 120), (150, 120, 100), (90, 110, 140)])
        p = realce.metal("corrugated_iron", x1 - (x0 + 30), 180, 150, tinte, fuerza_relieve=1.0,
                         oxido=1.0, semilla=random.randint(0, 9999))
        img.paste(p, (x0 + 30, piso - 194))
        d.rectangle([x0 + 26, piso - 198, x1 + 4, piso - 14], outline=(55, 55, 58), width=5)  # marco
        d.line([(cx, piso - 194), (cx, piso - 14)], fill=(55, 55, 58), width=4)            # dos hojas
        for yy in (piso - 150, piso - 60):
            d.rectangle([cx - 14, yy, cx - 4, yy + 8], fill=(60, 60, 62))                   # pasadores
    elif tipo == "ventana":
        ventana(d, cx, piso - 180, 120, 100)
    elif tipo == "despensa":
        toldo = random.choice(TOLDOS)
        d.rectangle([x0 + 14, piso - 175, x0 + 4 * PX - 14, piso - 14], fill=(55, 60, 66))
        realce.vidrio(d, x0 + 22, piso - 165, x0 + 4 * PX - 22, piso - 60, semilla=random.randint(0, 9999))
        for i in range(6):  # productos en la vidriera
            c = random.choice([(220, 60, 40), (240, 200, 40), (40, 120, 200), (250, 250, 250)])
            px = x0 + 40 + i * 42
            d.rectangle([px, piso - 110, px + 28, piso - 62], fill=c)
        for i in range(0, 4 * PX - 20, 34):  # toldo a rayas
            c = toldo if (i // 34) % 2 == 0 else (245, 245, 245)
            d.polygon([(x0 + 10 + i, piso - 215), (x0 + 44 + i, piso - 215), (x0 + 50 + i, piso - 178), (x0 + 16 + i, piso - 178)], fill=c)
        d.rectangle([x0 + 10, piso - 240, x0 + 4 * PX - 10, piso - 216], fill=oscurecer(toldo, 0.8))
        _salientes.append((x0 + 10, piso - 177, x0 + 4 * PX - 10))


def fachada_pb(color, semilla):
    random.seed(semilla)
    _salientes.clear()
    img = realce.aplicar_grano(Image.new("RGB", (12 * PX, 256), color), "white_stucco", 520, 0.16)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 256 - 40, 12 * PX, 256], fill=oscurecer(color, 0.62))  # zócalo
    tipos = ["puerta", "garaje", "ventana", "ventana", "despensa", "porton_chapa"]
    for m in range(3):
        modulo_pb(d, m * 4 * PX, color, random.choice(tipos))
    d.rectangle([0, 0, 12 * PX, 10], fill=oscurecer(color, 0.85))  # moldura
    img = realce.sombra_bajo(img, [(0, 10, 12 * PX)] + list(_salientes))
    return realce.mugre(img, semilla, bordes_y=[11] + [s[1] for s in _salientes])


def fachada_piso(color, semilla):
    random.seed(semilla)
    _salientes.clear()
    img = realce.aplicar_grano(Image.new("RGB", (12 * PX, 256), color), "white_stucco", 520, 0.16)
    d = ImageDraw.Draw(img)
    for m in range(3):
        cx = m * 4 * PX + 2 * PX
        if random.random() < 0.35:  # balcón
            ventana(d, cx, 50, 130, 150, con_reja=False)
            d.rectangle([cx - 90, 190, cx + 90, 200], fill=(200, 200, 200))
            reja(d, cx - 90, 150, cx + 90, 195, paso=10)
            _salientes.append((cx - 90, 200, cx + 90))
        else:
            ventana(d, cx, 60, 120, 110, con_reja=random.random() < 0.7)
        if random.random() < 0.5:
            aire_acondicionado(d, cx + random.choice([-110, 110]), 70)
    d.rectangle([0, 246, 12 * PX, 256], fill=oscurecer(color, 0.8))  # losa entre pisos
    img = realce.sombra_bajo(img, list(_salientes))
    return realce.mugre(img, semilla, bordes_y=[s[1] for s in _salientes], suelo=False)


def pared(color, semilla):
    if color == COLORES[2]:  # el terracota es ladrillo visto, muy común en Asunción
        img = realce.textura_foto("brick_wall_02", 256, 256, 256, tinte=(235, 150, 120), fuerza_tinte=0.35)
    else:
        img = realce.aplicar_grano(Image.new("RGB", (256, 256), color), "white_stucco", 400, 0.14)
    return realce.mugre(img, semilla, bordes_y=[0], suelo=False, fuerza=0.6)


def techo():
    img = realce.textura_foto("concrete_wall_008", 256, 256, 256, tinte=(150, 148, 142), fuerza_tinte=0.4)
    return realce.mugre(img, 7, suelo=False)


def raudal():
    """Agua de raudal: marrón turbia, con corrientes onduladas y espuma (flujo a lo largo de U)."""
    import math
    random.seed(3)
    W = 512
    img = Image.new("RGB", (W, W), (92, 76, 58))
    img = ruido(img, 35, semilla=3)
    d = ImageDraw.Draw(img)
    # corrientes: líneas onduladas que se repiten sin cortes en U
    for _ in range(260):
        y0 = random.uniform(0, W)
        amp, fase = random.uniform(2, 9), random.uniform(0, 6.28)
        ondas = random.choice([1, 2, 3])
        x0 = random.uniform(0, W); largo = random.uniform(60, 260)
        c = random.choice([(128, 104, 76), (146, 124, 96), (74, 60, 44), (170, 172, 168), (150, 156, 160)])
        ancho = random.randint(2, 6)
        pts = []
        for k in range(40):
            x = x0 + largo * k / 39
            pts.append((x, y0 + amp * math.sin(2 * math.pi * ondas * x / W + fase)))
        for dx in (-W, 0, W):
            for dy in (-W, 0, W):
                d.line([(x + dx, y + dy) for x, y in pts], fill=c, width=ancho)
    # espuma: manchas claras alargadas
    for _ in range(70):
        x, y = random.uniform(0, W), random.uniform(0, W)
        lx, ly = random.uniform(25, 70), random.uniform(3, 9)
        for dx in (-W, 0, W):
            for dy in (-W, 0, W):
                d.ellipse([x + dx, y + dy, x + lx + dx, y + ly + dy], fill=(215, 200, 170))
    return img.filter(ImageFilter.GaussianBlur(1.2))


def lomada():
    img = Image.new("RGB", (256, 256), (168, 164, 152))
    return ruido(img, 30, semilla=9).filter(ImageFilter.GaussianBlur(0.8))


def bache():
    random.seed(5)
    img = Image.new("RGB", (256, 256), (45, 43, 40))
    img = ruido(img, 40, semilla=5)
    d = ImageDraw.Draw(img)
    for _ in range(14):  # grietas
        x, y = random.randint(0, 255), random.randint(0, 255)
        pts = [(x, y)]
        for _ in range(8):
            x += random.randint(-25, 25); y += random.randint(-25, 25); pts.append((x, y))
        d.line(pts, fill=(20, 18, 16), width=random.randint(2, 4))
    for _ in range(300):  # piedritas sueltas
        x, y = random.randint(0, 255), random.randint(0, 255)
        g = random.randint(90, 150)
        d.ellipse([x, y, x + 4, y + 4], fill=(g, g - 5, g - 12))
    return img




def color_liso(c):
    return Image.new("RGB", (32, 32), c)


ABREVIATURAS = [("Doctor ", "Dr. "), ("General ", "Gral. "), ("Teniente ", "Tte. "), ("Mariscal ", "Mcal. "),
                ("Comandante ", "Cmte. "), ("Capitán ", "Cap. "), ("Senador ", "Sen. "), ("Monseñor ", "Mons. "),
                ("Avenida ", "Avda. "), ("Coronel ", "Cnel. "), ("Mayor ", "My. "), ("Presidente ", "Pdte. ")]


def abreviar(nombre):
    for a, b in ABREVIATURAS:
        nombre = nombre.replace(a, b)
    return nombre


def slug(nombre):
    s = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def cartel(nombre):
    """Cartel de nomenclatura: placa azul con letras blancas."""
    img = Image.new("RGB", (512, 128), (25, 70, 150))
    d = ImageDraw.Draw(img)
    d.rectangle([5, 5, 506, 122], outline=(245, 245, 245), width=5)
    texto = abreviar(nombre)
    tam = 64
    while tam > 18:
        f = ImageFont.truetype(FUENTE, tam)
        x0, y0, x1, y1 = d.textbbox((0, 0), texto, font=f)
        if x1 - x0 <= 470:
            break
        tam -= 2
    d.text(((512 - (x1 - x0)) / 2 - x0, (128 - (y1 - y0)) / 2 - y0), texto, font=f, fill=(250, 250, 250))
    return img


# ------------------------------------------------------------------ carteles de negocios
NEGOCIOS = [  # (rubro, subtítulo, fondo, letras)
    ("LOMITERÍA", "El Gordo - Lomito árabe", (200, 30, 30), (255, 230, 60)),
    ("GOMERÍA", "24 horas - Gomero de turno", (20, 20, 20), (255, 200, 0)),
    ("DESPENSA", "Doña Rosa", (30, 110, 60), (255, 255, 255)),
    ("COPETÍN", "Menú del día 15.000 Gs", (240, 240, 230), (180, 20, 20)),
    ("FARMACIA", "De turno", (20, 140, 70), (255, 255, 255)),
    ("CHIPERÍA", "Chipa caliente", (230, 170, 40), (90, 40, 10)),
    ("FERRETERÍA", "El Tornillo Feliz", (30, 60, 140), (255, 210, 0)),
    ("PELUQUERÍA", "Unisex - Corte 20.000", (220, 80, 150), (255, 255, 255)),
    ("MECÁNICA", "Chapería y pintura", (60, 60, 65), (240, 240, 240)),
    ("YUYERÍA", "Remedio yuyo para tu tereré", (40, 120, 40), (240, 255, 200)),
    ("BODEGA", "Cerveza bien fría", (20, 50, 110), (255, 255, 255)),
    ("LOMITERÍA", "Don Bati - Lomito y hamburguesa", (250, 200, 20), (150, 20, 20)),
    ("CYBER", "Fotocopias - Impresiones", (10, 10, 10), (0, 255, 120)),
    ("ASADITO", "Asadito 3.000 Gs", (120, 30, 20), (255, 220, 120)),
    ("LIBRERÍA", "Útiles escolares", (240, 200, 30), (30, 30, 120)),
    ("SURTIDOS", "Todo barato", (250, 120, 20), (255, 255, 255)),
]


def cartel_negocio(rubro, sub, fondo, letras):
    img = Image.new("RGB", (512, 128), fondo)
    d = ImageDraw.Draw(img)
    d.rectangle([3, 3, 508, 124], outline=oscurecer(fondo, 0.6), width=6)
    def ajustar(texto, tam, ancho):
        while tam > 10:
            f = ImageFont.truetype(FUENTE, tam)
            x0, y0, x1, y1 = d.textbbox((0, 0), texto, font=f)
            if x1 - x0 <= ancho:
                return f, (x0, y0, x1, y1)
            tam -= 2
        return f, d.textbbox((0, 0), texto, font=f)
    f, (x0, y0, x1, y1) = ajustar(rubro, 66, 480)
    d.text(((512 - (x1 - x0)) / 2 - x0, 12 - y0), rubro, font=f, fill=letras,
           stroke_width=2, stroke_fill=oscurecer(fondo, 0.5))
    f, (x0, y0, x1, y1) = ajustar(sub, 26, 470)
    d.text(((512 - (x1 - x0)) / 2 - x0, 88 - y0), sub, font=f, fill=letras)
    # desgaste del sol y la lluvia
    for _ in range(60):
        x, y = random.randint(0, 511), random.randint(0, 127)
        d.point((x, y), fill=oscurecer(fondo, random.uniform(0.7, 1.2)))
    return img


def cartel_banco():
    """Banco inventado (no imita a ningún banco real): violeta, con un tatú (armadillo) estilizado."""
    img = Image.new("RGB", (512, 128), (245, 243, 250))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 120, 127], fill=(95, 40, 140))
    d.ellipse([18, 46, 102, 100], fill=(230, 215, 245))                  # caparazón
    for x in (36, 52, 68, 84):
        d.line([(x, 50), (x, 98)], fill=(95, 40, 140), width=4)          # bandas
    d.ellipse([92, 60, 112, 80], fill=(230, 215, 245))                    # cabeza
    d.text((140, 18), "Banco Tatú", font=ImageFont.truetype(FUENTE, 60), fill=(95, 40, 140))
    d.text((142, 90), "Tu plata, ¿segura?", font=ImageFont.truetype(FUENTE, 24), fill=(90, 90, 90))
    return img


def volt():
    """Calcomanía de una app de viajes inventada: "Pyaʼe" (rápido, en guaraní), fucsia."""
    img = Image.new("RGB", (256, 128), (250, 240, 246))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([4, 4, 251, 123], radius=18, outline=(200, 20, 120), width=6)
    d.text((26, 18), "Pya'e", font=ImageFont.truetype(FUENTE, 76), fill=(200, 20, 120))
    return img


def precinto():
    img = Image.new("RGB", (1024, 64), (250, 215, 0))
    d = ImageDraw.Draw(img)
    f = ImageFont.truetype(FUENTE, 34)
    x = 10
    while x < 1024:
        d.text((x, 12), "PRECINTO POLICIAL · NO PASAR ·", font=f, fill=(15, 15, 15))
        x += 560
    d.rectangle([0, 0, 1023, 5], fill=(15, 15, 15)); d.rectangle([0, 58, 1023, 63], fill=(15, 15, 15))
    return img


# ------------------------------------------------------------------ caos urbano
PALETA = [  # 8 x 8 celdas de 32 px: colores de pelaje, ropa, piel, vehículos
    (120, 80, 45), (175, 130, 80), (40, 35, 30), (225, 215, 195), (150, 100, 60), (90, 70, 55), (200, 170, 120), (60, 50, 45),   # perros
    (200, 40, 40), (40, 90, 170), (240, 240, 240), (30, 30, 30), (230, 200, 40), (40, 140, 70), (150, 60, 150), (230, 120, 40),   # ropa
    (240, 200, 165), (200, 150, 110), (150, 100, 70), (95, 65, 45), (60, 40, 30), (30, 25, 20), (180, 180, 180), (110, 80, 50),   # piel / pelo
    (180, 30, 30), (20, 60, 140), (230, 230, 230), (25, 25, 28), (200, 200, 205), (120, 20, 20), (20, 110, 60), (230, 180, 20),   # autos y motos
    (40, 40, 42), (90, 120, 140), (250, 240, 200), (220, 60, 30), (160, 160, 165), (15, 15, 15), (255, 255, 255), (70, 90, 110),  # ruedas, vidrio, faros
]


def paleta():
    img = Image.new("RGB", (256, 256), (128, 128, 128))
    d = ImageDraw.Draw(img)
    for k, c in enumerate(PALETA):
        x, y = (k % 8) * 32, (k // 8) * 32
        d.rectangle([x, y, x + 31, y + 31], fill=c)
    return img


def colectivo(color_base, franjas, linea, semilla):
    """Atlas 1024x512 de un colectivo viejo: lado (arriba), frente, trasera y techo (abajo)."""
    random.seed(semilla)
    img = Image.new("RGB", (1024, 512), color_base)
    d = ImageDraw.Draw(img)
    # --- lado (1024 x 256 = 11.5 m x 2.9 m)
    for k, c in enumerate(franjas):
        y = 150 + k * 18
        d.rectangle([0, y, 1023, y + 12], fill=c)
    d.polygon([(0, 230), (1023, 200), (1023, 214), (0, 244)], fill=franjas[0])  # franja diagonal
    for k in range(9):  # ventanillas
        x = 120 + k * 98
        d.rectangle([x, 40, x + 84, 118], fill=(55, 70, 80))
        d.rectangle([x, 40, x + 84, 52], fill=(35, 45, 50))
    d.rectangle([20, 40, 100, 236], fill=(50, 60, 68))  # puerta delantera
    d.line([(60, 40), (60, 236)], fill=(30, 30, 30), width=3)
    d.rectangle([0, 236, 1023, 255], fill=(45, 45, 48))  # zócalo
    for _ in range(40):  # óxido y abolladuras
        x, y = random.randint(0, 1020), random.randint(120, 250)
        r = random.randint(3, 14)
        d.ellipse([x - r, y - r // 2, x + r, y + r // 2], fill=(130, 70, 35))
    f = ImageFont.truetype(FUENTE, 70)
    d.text((560, 125), linea, font=f, fill=(250, 250, 250), stroke_width=3, stroke_fill=(30, 30, 30))
    # --- frente (256 x 256)
    d.rectangle([0, 256, 255, 511], fill=color_base)
    d.rectangle([14, 280, 241, 380], fill=(60, 80, 92))  # parabrisas
    d.rectangle([40, 262, 216, 278], fill=(20, 20, 20))
    d.text((95, 258), linea, font=ImageFont.truetype(FUENTE, 18), fill=(255, 190, 40))  # cartel de línea
    for k, c in enumerate(franjas):
        d.rectangle([0, 400 + k * 10, 255, 406 + k * 10], fill=c)
    d.ellipse([18, 440, 58, 480], fill=(250, 240, 200)); d.ellipse([198, 440, 238, 480], fill=(250, 240, 200))
    d.rectangle([70, 450, 186, 490], fill=(40, 40, 40))  # parrilla
    # --- trasera (256 x 256)
    d.rectangle([256, 256, 511, 511], fill=color_base)
    d.rectangle([280, 280, 487, 360], fill=(55, 70, 80))
    d.rectangle([270, 450, 300, 480], fill=(200, 30, 30)); d.rectangle([467, 450, 497, 480], fill=(200, 30, 30))
    d.rectangle([300, 400, 467, 420], fill=franjas[0])
    for _ in range(25):  # hollín del escape
        x, y = random.randint(270, 500), random.randint(470, 510)
        d.ellipse([x - 8, y - 4, x + 8, y + 4], fill=(30, 30, 30))
    # --- techo y ruedas (resto)
    d.rectangle([512, 256, 1023, 511], fill=(185, 185, 180))
    d.ellipse([770, 300, 970, 500], fill=(25, 25, 25)); d.ellipse([830, 360, 910, 440], fill=(150, 150, 150))
    return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("salida")
    ap.add_argument("--calles", nargs="*", default=[])
    a = ap.parse_args()
    os.makedirs(a.salida, exist_ok=True)
    g = lambda img, n: img.save(os.path.join(a.salida, n))

    def g_relieve(img, n, grano="white_stucco", lado=520):
        """Guarda la textura y su mapa de relieve (n_Normal.png)."""
        g(img, n)
        fino = realce.detalle(grano, img.size[0], img.size[1], lado)
        realce.normal_map(img, fino).save(os.path.join(a.salida, n.replace(".png", "_Normal.png")))
    for k, c in enumerate(COLORES):
        g_relieve(fachada_pb(c, 10 + k), "gtasu_fachada_pb_%d.png" % k)
        g_relieve(fachada_piso(c, 50 + k), "gtasu_fachada_piso_%d.png" % k)
        g_relieve(pared(c, k), "gtasu_pared_%d.png" % k, "brick_wall_02" if k == 2 else "white_stucco", 256 if k == 2 else 400)
    g_relieve(techo(), "gtasu_techo.png", "concrete_wall_008", 256)
    g(raudal(), "gtasu_raudal.png")
    Image.new("RGBA", (32, 32), (0, 0, 0, 0)).save(os.path.join(a.salida, "gtasu_raudal_fisica.png"))  # invisible
    g(bache(), "gtasu_bache.png")
    g(lomada(), "gtasu_lomada.png")
    g(color_liso((120, 122, 125)), "gtasu_poste.png")
    g(paleta(), "gtasu_paleta.png")
    random.seed(11)
    for k, (rubro, sub, fondo, letras) in enumerate(NEGOCIOS):
        g(cartel_negocio(rubro, sub, fondo, letras), "gtasu_negocio_%d.png" % k)
    g(cartel_banco(), "gtasu_banco.png")
    g(precinto(), "gtasu_precinto.png")
    g(volt(), "gtasu_volt.png")
    g(colectivo((235, 235, 228), [(200, 30, 35), (30, 70, 160)], "30", 1), "gtasu_colectivo_0.png")
    g(colectivo((240, 205, 50), [(30, 120, 60), (240, 240, 240)], "12", 2), "gtasu_colectivo_1.png")
    for n in a.calles:
        g(cartel(n), "gtasu_cartel_%s.png" % slug(n))
    print("TEXTURAS: %d colores de fachada, %d carteles -> %s" % (len(COLORES), len(a.calles), a.salida))


if __name__ == "__main__":
    main()
