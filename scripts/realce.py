"""
KartSuncion - realce de texturas (versión 1.1, mejora gráfica).

Toma las texturas que pintamos por programa (fachadas, paredes, techos) y les agrega:
  - el grano de un revoque, ladrillo, hormigón o chapa reales, de texturas fotográficas
    CC0 de Poly Haven (recursos_externos/polyhaven, ver CREDITS.md);
  - mugre: chorreaduras de humedad bajo molduras y ventanas, y suciedad cerca del suelo;
  - un mapa de relieve (normal map) para que la luz del juego marque ventanas, molduras y
    rugosidad.

Lo usan texturas_gtasu.py y texturas_mercado.py.
"""
import os, random
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

PH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "recursos_externos", "polyhaven")
_cache = {}


def foto(nombre, tipo="diff"):
    """Una textura de Poly Haven (1k). tipo: diff, nor, rough."""
    clave = (nombre, tipo)
    if clave not in _cache:
        _cache[clave] = Image.open(os.path.join(PH, "%s_%s_1k.jpg" % (nombre, tipo))).convert("RGB")
    return _cache[clave]


def mosaico(img, w, h, lado):
    """Repite img (escalada a lado x lado px) hasta cubrir w x h."""
    t = img.resize((lado, lado), Image.LANCZOS)
    out = Image.new(img.mode, (w, h))
    for y in range(0, h, lado):
        for x in range(0, w, lado):
            out.paste(t, (x, y))
    return out


def detalle(nombre, w, h, lado, contraste=1.0):
    """Luminancia de una foto, centrada en gris medio (128 = sin cambio)."""
    g = ImageOps.grayscale(mosaico(foto(nombre), w, h, lado)).filter(ImageFilter.GaussianBlur(1.2))
    g = ImageOps.autocontrast(g, cutoff=2)
    if contraste != 1.0:
        g = g.point(lambda v: max(0, min(255, int(128 + (v - 128) * contraste))))
    media = sum(i * c for i, c in enumerate(g.histogram())) / (w * h)
    return g.point(lambda v: max(0, min(255, int(v - media + 128))))


def aplicar_grano(img, nombre, lado=340, fuerza=0.55, mascara=None):
    """Multiplica el color por el grano de la foto (revoque, ladrillo...).
    mascara (L): dónde aplicarlo (255 = todo); sirve para no ensuciar vidrios y carteles."""
    w, h = img.size
    d = detalle(nombre, w, h, lado)
    # multiplicador: 128 -> 1.0 ; rango [1-fuerza/2, 1+fuerza/2]
    rgb = img.convert("RGB")
    # multiply(a, m) = a*m/255: con m = 127.5*factor queda a*factor/2, y se duplica sumándolo
    lut = [max(0, min(255, int(127.5 * (1 + (i - 128) / 128 * fuerza)))) for i in range(256)]
    mult = d.point(lut)
    sal = ImageChops.multiply(rgb, Image.merge("RGB", (mult, mult, mult)))
    sal = ImageChops.add(sal, sal)
    if mascara is not None:
        sal = Image.composite(sal, rgb, mascara)
    return sal


def textura_foto(nombre, w, h, lado, tinte=None, fuerza_tinte=0.0):
    """La foto repetida, opcionalmente teñida hacia un color."""
    t = mosaico(foto(nombre), w, h, lado)
    if tinte:
        t = Image.blend(t, ImageChops.multiply(t, Image.new("RGB", (w, h), tinte)), fuerza_tinte)
    return t


def mugre(img, semilla, bordes_y=(), suelo=True, fuerza=1.0):
    """Chorreaduras verticales que bajan desde las alturas bordes_y (molduras, alféizares)
    y suciedad cerca del suelo, como la humedad de las paredes de Asunción."""
    random.seed(semilla)
    w, h = img.size
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    for y0 in bordes_y:
        x = random.randint(0, 20)
        while x < w:
            largo = random.randint(15, 70)
            ancho = random.randint(2, 7)
            inten = random.randint(15, 45)
            for k in range(largo):  # se desvanece hacia abajo
                a = int(inten * (1 - k / largo))
                d.line([(x, y0 + k), (x + ancho, y0 + k)], fill=a)
            x += random.randint(8, 40)
    if suelo:
        mancha = detalle("worn_plaster_wall", w, h, 300, contraste=1.6)
        for y in range(h - 70, h):
            f = (y - (h - 70)) / 70.0
            fila = mancha.crop((0, y, w, y + 1)).point(lambda v, f=f: int(max(0, v - 90) * f * 0.9))
            m.paste(ImageChops.lighter(m.crop((0, y, w, y + 1)), fila), (0, y))
    m = m.filter(ImageFilter.GaussianBlur(1.5)).point(lambda v: int(min(255, v * fuerza)))
    sucio = ImageChops.multiply(img.convert("RGB"), Image.new("RGB", (w, h), (70, 64, 52)))
    return Image.composite(sucio, img.convert("RGB"), m)


def sombra_bajo(img, rects, alto=14, fuerza=110):
    """Sombra suave bajo salientes (balcones, alféizares, toldos): rects = [(x0, y, x1)]."""
    w, h = img.size
    m = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(m)
    for x0, y, x1 in rects:
        for k in range(alto):
            d.line([(x0 + 3, y + k), (x1 - 3, y + k)], fill=int(fuerza * (1 - k / alto)))
    m = m.filter(ImageFilter.GaussianBlur(2))
    negro = Image.new("RGB", (w, h), (20, 18, 15))
    return Image.composite(negro, img.convert("RGB"), m)


def normal_map(img, fino=None, fuerza=2.2, fuerza_fino=0.3):
    """Mapa de relieve a partir de la imagen (lo claro sobresale: marcos, molduras) más un
    relieve fino opcional (L, p. ej. el grano del revoque). Convención OpenGL (verde arriba)."""
    w, h = img.size
    alto = ImageOps.grayscale(img).filter(ImageFilter.GaussianBlur(1.6))
    px = alto.load()
    pf = fino.load() if fino is not None else None
    out = Image.new("RGB", (w, h))
    po = out.load()
    for y in range(h):
        ya, yb = max(0, y - 1), min(h - 1, y + 1)
        for x in range(w):
            xa, xb = max(0, x - 1), min(w - 1, x + 1)
            dx = (px[xb, y] - px[xa, y]) / 255.0 * fuerza
            dy = (px[x, yb] - px[x, ya]) / 255.0 * fuerza
            if pf is not None:
                dx += (pf[xb, y] - pf[xa, y]) / 255.0 * fuerza_fino
                dy += (pf[x, yb] - pf[x, ya]) / 255.0 * fuerza_fino
            nx, ny, nz = -dx, dy, 1.0
            n = (nx * nx + ny * ny + nz * nz) ** 0.5
            po[x, y] = (int((nx / n * 0.5 + 0.5) * 255), int((ny / n * 0.5 + 0.5) * 255),
                        int((nz / n * 0.5 + 0.5) * 255))
    return out


def vidrio(d, x0, y0, x1, y1, semilla=0):
    """Vidrio que refleja el cielo: degradado celeste arriba, oscuro abajo y un brillo."""
    random.seed(semilla)
    alto = max(1, y1 - y0)
    tono = random.choice([(150, 185, 210), (135, 165, 190), (165, 190, 205)])
    for k in range(alto + 1):
        f = k / alto
        c = tuple(int(a * (1 - f) + b * f) for a, b in zip(tono, (38, 48, 58)))
        d.line([(x0, y0 + k), (x1, y0 + k)], fill=c)
    ancho = x1 - x0
    bx = x0 + int(ancho * random.uniform(0.15, 0.45))
    d.polygon([(bx, y0), (bx + ancho // 6, y0), (bx + ancho // 6 - alto // 3, y1), (bx - alto // 3, y1)],
              fill=tuple(min(255, v + 25) for v in tono))


def metal(nombre, w, h, lado, tinte, fuerza_relieve=0.9, oxido=0.0, semilla=0):
    """Chapa acanalada o persiana (v1.2): la foto, teñida, con las ondas marcadas a partir de
    su mapa de relieve (el canal que inclina la luz a lo ancho para la chapa, a lo alto para
    la persiana) y, opcionalmente, manchas de óxido."""
    base = mosaico(foto(nombre), w, h, lado)
    nor = mosaico(foto(nombre, "nor"), w, h, lado)
    r, g, _ = nor.split()
    canal = r if nombre == "corrugated_iron" else g
    luz = canal.point(lambda v: max(0, min(255, int(128 + (v - 128) * 0.9 * fuerza_relieve))))
    gris = ImageOps.grayscale(base)
    gris = ImageOps.autocontrast(gris, cutoff=2).point(lambda v: int(128 + (v - 128) * 0.35))
    sombreado = ImageChops.multiply(gris, luz)
    sombreado = ImageChops.add(sombreado, sombreado)  # vuelve a ~128 = sin cambio
    color = Image.new("RGB", (w, h), tinte)
    out = ImageChops.multiply(color, Image.merge("RGB", (sombreado,) * 3))
    out = ImageChops.add(out, out)
    if oxido > 0:
        random.seed(semilla)
        m = detalle("worn_plaster_wall", w, h, 260, contraste=2.0).point(lambda v: int(min(140, max(0, v - 175) * 1.6 * oxido)))
        m = m.filter(ImageFilter.GaussianBlur(2))
        ox = ImageChops.multiply(out, Image.new("RGB", (w, h), (150, 80, 40)))
        out = Image.composite(ox, out, m)
    return out
