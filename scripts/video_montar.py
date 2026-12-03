#!/usr/bin/env python3
"""
KartSuncion - Monta el vídeo promocional a partir de los clips grabados con video_grabar.py.
Solo usa GStreamer (python3-gi) y Pillow: portada con el logo, tramos de carrera con el nombre
de la pista, fundidos encadenados, música de fondo y cierre.
Uso: python3 video_montar.py CARPETA_CLIPS SALIDA.mp4
"""
import math, os, sys, warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)
import audioop
import gi
gi.require_version("Gst", "1.0")
from gi.repository import Gst
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageEnhance

Gst.init(None)
RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CLIPS, SALIDA = sys.argv[1], os.path.abspath(sys.argv[2])
W, H, FPS, RATE = 1920, 1080, 30, 48000
FUNDIDO = 12  # fotogramas de fundido encadenado entre tomas (0,4 s)
LOGO = Image.open(os.path.join(RAIZ, "logo", "logo-kartsuncion.png")).convert("RGBA")
FUENTE = os.path.join(RAIZ, "stk-code", "data", "ttf", "SigmarOne.otf")
MUSICA = os.path.join(RAIZ, "stk-assets", "music", "hacienda.ogg")

# (clip, segundo de inicio, duración, rótulo)
TOMAS = [
    ("asu_villamorra", 4.5, 8.0, "Villa Morra"),
    ("asu_mcallopez", 26.0, 7.0, "Mariscal López"),
    ("asu_eusebioayala", 13.0, 7.0, "Eusebio Ayala"),
    ("asu_costanera", 14.0, 7.0, "La Costanera"),
    ("asu_mercado4", 7.0, 7.0, "Mercado 4"),
    ("asu_villamorra_noche", 26.0, 8.0, "Villa Morra de noche"),
]
INTRO, CIERRE = 4.0, 6.5


def fuente(tam):
    return ImageFont.truetype(FUENTE, tam)


def texto_con_borde(d, xy, txt, f, relleno, borde=(20, 20, 30), grosor=5, anchor="mm"):
    d.text(xy, txt, font=f, fill=relleno, anchor=anchor, stroke_width=grosor, stroke_fill=borde)


# ---------- lectura de clips ----------
def leer_tramo(ruta, inicio, dur):
    """Generador de fotogramas RGB WxH del tramo [inicio, inicio+dur)."""
    p = Gst.parse_launch(
        f'filesrc location="{ruta}" ! matroskademux ! h264parse ! avdec_h264 ! videoconvert ! '
        "video/x-raw,format=RGB ! appsink name=v sync=false max-buffers=8")
    v = p.get_by_name("v")
    p.set_state(Gst.State.PAUSED)
    p.get_state(Gst.CLOCK_TIME_NONE)
    p.seek(1.0, Gst.Format.TIME, Gst.SeekFlags.FLUSH | Gst.SeekFlags.ACCURATE,
           Gst.SeekType.SET, int(inicio * Gst.SECOND), Gst.SeekType.NONE, 0)
    p.set_state(Gst.State.PLAYING)
    ultimo = None
    for _ in range(int(round(dur * FPS))):
        s = v.emit("try-pull-sample", 5 * Gst.SECOND)
        if s is not None:
            b = s.get_buffer()
            st = s.get_caps().get_structure(0)
            w, h = st.get_value("width"), st.get_value("height")
            im = Image.frombuffer("RGB", (w, h), b.extract_dup(0, b.get_size()), "raw", "RGB", 0, 1)
            lienzo = Image.new("RGB", (W, H), (0, 0, 0))
            lienzo.paste(im, ((W - w) // 2, (H - h) // 2))  # franjas finas si la ventana no es 16:9
            ultimo = lienzo
        yield ultimo
    p.set_state(Gst.State.NULL)


def leer_pcm(desc, inicio, seg):
    """Audio S16LE estéreo 48 kHz de 'seg' segundos desde 'inicio'."""
    p = Gst.parse_launch(desc + " ! audioconvert ! audioresample ! "
                         f"audio/x-raw,format=S16LE,rate={RATE},channels=2,layout=interleaved ! "
                         "appsink name=a sync=false")
    a = p.get_by_name("a")
    p.set_state(Gst.State.PAUSED)
    p.get_state(Gst.CLOCK_TIME_NONE)
    if inicio:
        p.seek_simple(Gst.Format.TIME, Gst.SeekFlags.FLUSH | Gst.SeekFlags.ACCURATE, int(inicio * Gst.SECOND))
    p.set_state(Gst.State.PLAYING)
    datos, falta = bytearray(), int(seg * RATE) * 4
    while len(datos) < falta:
        s = a.emit("try-pull-sample", 5 * Gst.SECOND)
        if s is None:
            break
        b = s.get_buffer()
        datos.extend(b.extract_dup(0, b.get_size()))
    p.set_state(Gst.State.NULL)
    return ajustar(datos, falta // 4)


def ajustar(audio, muestras):
    audio = bytes(audio[:muestras * 4])
    return audio + bytes(muestras * 4 - len(audio))


def envolvente(audio, entrada, salida):
    """Rampa de volumen lineal al principio y al final (en muestras)."""
    n = len(audio) // 4
    out = bytearray(audio)
    paso = 480
    for i in range(0, n, paso):
        g = 1.0
        if entrada and i < entrada:
            g = i / entrada
        if salida and i > n - salida:
            g = min(g, max(0.0, (n - i) / salida))
        if g < 1.0:
            j = min(n, i + paso)
            out[i * 4:j * 4] = audioop.mul(bytes(out[i * 4:j * 4]), 2, g)
    return bytes(out)


# ---------- gráficos ----------
def fondo_borroso(im):
    f = im.resize((W // 4, H // 4)).filter(ImageFilter.GaussianBlur(6)).resize((W, H))
    f = ImageEnhance.Brightness(f).enhance(0.55)
    return ImageEnhance.Color(f).enhance(1.2)


def suave(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def rebote(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3 * math.cos(t * math.pi * 1.6)


def pegar_logo(lienzo, cx, cy, alto, alfa=1.0):
    if alto < 4 or alfa <= 0:
        return
    lg = LOGO.resize((int(LOGO.width * alto / LOGO.height), int(alto)), Image.LANCZOS)
    if alfa < 1:
        lg.putalpha(lg.getchannel("A").point(lambda x: int(x * alfa)))
    lienzo.alpha_composite(lg, (int(cx - lg.width / 2), int(cy - lg.height / 2)))


def capa_texto(lineas, alfa):
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    for (xy, txt, tam, color, grosor) in lineas:
        texto_con_borde(d, xy, txt, fuente(tam), color, grosor=grosor)
    if alfa < 1:
        capa.putalpha(capa.getchannel("A").point(lambda x: int(x * alfa)))
    return capa


def cuadro_intro(fondo, t):
    c = fondo.convert("RGBA")
    pegar_logo(c, W / 2, 470, 720 * rebote(t / 0.9))
    a = suave((t - 1.0) / 0.5)
    if a > 0:
        c.alpha_composite(capa_texto([((W / 2, 945), "¡Sobreviví al tráfico de Asunción!", 64,
                                       (255, 214, 60), 6)], a))
    img = c.convert("RGB")
    if t < 0.5:
        img = Image.blend(Image.new("RGB", (W, H)), img, suave(t / 0.5))
    return img


def cuadro_cierre(fondo, t, dur):
    c = fondo.convert("RGBA")
    pegar_logo(c, W / 2, 330, 540 * rebote(t / 0.8))
    lineas = [
        ((W / 2, 690), "Gratis y libre", 78, (255, 214, 60), 7),
        ((W / 2, 800), "6 pistas · 5 choferes · pantalla dividida", 46, (255, 255, 255), 5),
        ((W / 2, 880), "Linux y Windows", 46, (255, 255, 255), 5),
        ((W / 2, 985), "chindasvinto.itch.io/kartsuncion", 50, (120, 220, 255), 5),
    ]
    a = suave((t - 0.6) / 0.6)
    if a > 0:
        c.alpha_composite(capa_texto(lineas, a))
    img = c.convert("RGB")
    if t > dur - 1.0:
        img = Image.blend(img, Image.new("RGB", (W, H)), suave((t - (dur - 1.0)) / 1.0))
    return img


def rotulo(img, txt, t, dur):
    """Nombre de la pista arriba al centro: entra y sale con un fundido corto."""
    a = min(suave((t - 0.3) / 0.35), suave((dur - 0.5 - t) / 0.35))
    if a <= 0:
        return img
    f = fuente(54)
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    l, tp, r, b = d.textbbox((0, 0), txt, font=f)
    ancho, alto = r - l + 80, b - tp + 36
    y = 95 - int((1 - a) * 25)
    x0 = (W - ancho) // 2
    d.rounded_rectangle((x0, y, x0 + ancho, y + alto), radius=alto // 2, fill=(213, 43, 30, 235),
                        outline=(255, 255, 255, 255), width=5)
    d.text((W // 2, y + alto // 2), txt, font=f, fill=(255, 255, 255), anchor="mm",
           stroke_width=3, stroke_fill=(90, 10, 10))
    capa.putalpha(capa.getchannel("A").point(lambda x: int(x * a)))
    c = img.convert("RGBA")
    c.alpha_composite(capa)
    return c.convert("RGB")


# ---------- salida ----------
def abrir_salida():
    p = Gst.parse_launch(
        f"appsrc name=v is-live=false format=time do-timestamp=false "
        f"caps=video/x-raw,format=RGB,width={W},height={H},framerate={FPS}/1 ! queue max-size-buffers=30 ! "
        "videoconvert ! video/x-raw,format=I420 ! "
        "x264enc speed-preset=medium bitrate=16000 key-int-max=60 ! video/x-h264,profile=high ! h264parse ! queue ! mux. "
        f"appsrc name=a format=time caps=audio/x-raw,format=S16LE,rate={RATE},channels=2,layout=interleaved ! "
        "queue ! audioconvert ! avenc_aac bitrate=256000 ! aacparse ! queue ! mux. "
        f'mp4mux name=mux faststart=true ! filesink location="{SALIDA}"')
    p.set_state(Gst.State.PLAYING)
    return p, p.get_by_name("v"), p.get_by_name("a")


def main():
    n_intro, n_cierre = int(INTRO * FPS), int(CIERRE * FPS)
    n_tomas = [int(round(d * FPS)) for _, _, d, _ in TOMAS]
    n_total = n_intro + sum(n_tomas) + n_cierre - FUNDIDO * (len(TOMAS) + 1)
    muestras_total = n_total * RATE // FPS
    print(f"Duración: {n_total / FPS:.1f} s", flush=True)

    # --- 1) audio: efectos del juego encadenados igual que la imagen + música de fondo
    efectos = bytearray(muestras_total * 4)
    pos = n_intro - FUNDIDO  # fotograma donde empieza cada toma
    rampa = FUNDIDO * RATE // FPS
    for (clip, ini, dur, txt), n in zip(TOMAS, n_tomas):
        ruta = os.path.join(CLIPS, clip + ".mkv")
        tramo = leer_pcm(f'filesrc location="{ruta}" ! matroskademux ! flacdec', ini, n / FPS)
        tramo = envolvente(tramo, rampa, rampa)
        a = pos * RATE // FPS * 4
        efectos[a:a + len(tramo)] = audioop.add(bytes(efectos[a:a + len(tramo)]), tramo, 2)[:len(efectos) - a]
        pos += n - FUNDIDO
    musica = envolvente(leer_pcm(f'filesrc location="{MUSICA}" ! decodebin', 0, muestras_total / RATE),
                        RATE // 2, int(RATE * 1.5))
    mezcla = audioop.add(audioop.mul(musica, 2, 0.55), audioop.mul(bytes(efectos), 2, 0.85), 2)
    print("Audio listo", flush=True)

    # --- 2) vídeo, intercalando el audio para que el muxer no acumule
    pipe, vsrc, asrc = abrir_salida()
    num, audio_enviado = [0], [0]

    def emitir(img):
        buf = Gst.Buffer.new_wrapped(img.tobytes())
        buf.pts = num[0] * Gst.SECOND // FPS
        buf.duration = Gst.SECOND // FPS
        vsrc.emit("push-buffer", buf)
        num[0] += 1
        hasta = min(len(mezcla) // 4, (num[0] + FPS) * RATE // FPS)  # audio 1 s por delante
        if hasta > audio_enviado[0]:
            trozo = mezcla[audio_enviado[0] * 4:hasta * 4]
            ab = Gst.Buffer.new_wrapped(trozo)
            ab.pts = audio_enviado[0] * Gst.SECOND // RATE
            ab.duration = (hasta - audio_enviado[0]) * Gst.SECOND // RATE
            asrc.emit("push-buffer", ab)
            audio_enviado[0] = hasta
        if num[0] % 150 == 0:
            print(f"  {num[0]}/{n_total}", flush=True)

    gens = [leer_tramo(os.path.join(CLIPS, c + ".mkv"), ini, d) for c, ini, d, _ in TOMAS]
    primer = next(gens[0])
    fondo_intro = fondo_borroso(primer)
    cola = []  # últimos FUNDIDO fotogramas de lo anterior, para el fundido encadenado
    for i in range(n_intro):
        img = cuadro_intro(fondo_intro, i / FPS)
        if i >= n_intro - FUNDIDO:
            cola.append(img)
        else:
            emitir(img)

    ultimo = primer
    for k, ((clip, ini, dur, txt), n, gen) in enumerate(zip(TOMAS, n_tomas, gens)):
        nueva_cola = []
        for i in range(n):
            img = primer if (k == 0 and i == 0) else (next(gen, None) or ultimo)
            ultimo = img
            img = rotulo(img, txt, i / FPS, n / FPS)
            if i < len(cola):
                img = Image.blend(cola[i], img, (i + 1) / (FUNDIDO + 1))
            if i >= n - FUNDIDO:
                nueva_cola.append(img)
            else:
                emitir(img)
        gen.close()
        cola = nueva_cola
        print(f"Toma {k + 1}/{len(TOMAS)}: {txt}", flush=True)

    fondo_cierre = fondo_borroso(ultimo)
    for i in range(n_cierre):
        img = cuadro_cierre(fondo_cierre, i / FPS, CIERRE)
        if i < len(cola):
            img = Image.blend(cola[i], img, (i + 1) / (FUNDIDO + 1))
        emitir(img)

    vsrc.emit("end-of-stream")
    asrc.emit("end-of-stream")
    msg = pipe.get_bus().timed_pop_filtered(Gst.CLOCK_TIME_NONE, Gst.MessageType.EOS | Gst.MessageType.ERROR)
    if msg.type == Gst.MessageType.ERROR:
        print("ERROR", msg.parse_error())
    pipe.set_state(Gst.State.NULL)
    print("VIDEO OK", SALIDA, f"{num[0] / FPS:.1f} s")


main()
