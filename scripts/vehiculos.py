"""
KartSuncion - Fabrica los vehículos jugables (karts) y sus choferes.

Uso: blender -b -noaudio --python vehiculos.py -- RUTA/stk-assets

Vehículos (de más liviano a más pesado): Mitã, Karumbé, Mbarete, Colectivo.
Choferes: Don Toto, Ña Rosa, Juancito, Mari y Kapi'yva (capibara).
Cada chofer tiene su vehículo (ASIGNACION), no todas las combinaciones.
Crea stk-assets/karts/gtasu_<vehiculo>_<chofer>/ con modelo, ruedas, ícono,
sombra y kart.xml (física propia de cada vehículo).
Nombres propios en guaraní: no se usan marcas ni modelos reales.
"""
import bpy, bmesh, math, os, sys, shutil
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFilter

ASSETS = sys.argv[sys.argv.index("--") + 1]
KARTS = os.path.join(ASSETS, "karts")
TEXDIR = os.path.join(ASSETS, "textures")
SOLO = sys.argv[sys.argv.index("--") + 2:] if len(sys.argv) > sys.argv.index("--") + 2 else []

# ------------------------------------------------------------------ paleta de los karts
PALETA = {
    "rojo": (200, 35, 35), "plata": (185, 188, 192), "blanco": (240, 240, 236), "amarillo": (240, 200, 40),
    "negro": (25, 25, 28), "gris": (90, 92, 96), "vidrio": (60, 80, 95), "faro": (250, 245, 210),
    "luz_roja": (210, 30, 30), "llanta": (175, 175, 180), "asiento": (60, 45, 40), "azul": (30, 70, 160),
    "piel_clara": (241, 205, 175), "piel_morena": (196, 140, 100), "piel_oscura": (110, 72, 48),
    "pelo_negro": (30, 25, 22), "pelo_castano": (95, 60, 35), "pelo_rubio": (215, 180, 100),
    "remera_roja": (210, 40, 40), "remera_azul": (40, 90, 180), "remera_verde": (40, 140, 70),
    "remera_rosa": (230, 110, 160), "remera_amarilla": (240, 200, 40), "jean": (50, 70, 120),
    "capi": (140, 95, 60), "capi_oscuro": (95, 62, 40), "capi_nariz": (40, 30, 25), "ojo": (15, 15, 15),
    "gorra": (200, 30, 30), "verde_oscuro": (20, 90, 50), "naranja": (240, 120, 20),
    "banana": (245, 212, 55), "banana_verde": (160, 175, 55), "cabo": (70, 55, 30), "madera": (165, 118, 68),
}
NOMBRES = list(PALETA)
CEL = 8  # celdas por lado (64 colores máx.)


def uv(color):
    k = NOMBRES.index(color)
    return ((k % CEL + 0.5) / CEL, 1 - (k // CEL + 0.5) / CEL)


def crear_paleta():
    img = Image.new("RGB", (256, 256), (128, 128, 128))
    d = ImageDraw.Draw(img)
    for k, n in enumerate(NOMBRES):
        x, y = (k % CEL) * 32, (k // CEL) * 32
        d.rectangle([x, y, x + 31, y + 31], fill=PALETA[n])
    ruta = os.path.join(TEXDIR, "gtasu_kart_paleta.png")
    img.save(ruta)
    # v1.1: mapa de brillo (R = brillo, G = metal, B = luz propia): pintura brillante,
    # vidrios espejados, goma y telas mates, faros y luces que brillan solos
    br = Image.new("RGB", (256, 256), (60, 0, 0))
    db = ImageDraw.Draw(br)
    for k, n in enumerate(NOMBRES):
        x, y = (k % CEL) * 32, (k // CEL) * 32
        if n in ("vidrio",):
            v = (235, 40, 0)
        elif n in ("faro", "luz_roja"):
            v = (200, 0, 150)
        elif n in ("llanta", "plata"):
            v = (210, 200, 0)
        elif n.startswith(("piel", "pelo", "remera", "capi", "ojo", "gorra", "jean", "asiento", "banana", "cabo", "madera")) \
                or n in ("negro", "gris"):
            v = (45, 0, 0)
        else:  # pinturas de carrocería
            v = (190, 60, 0)
        db.rectangle([x, y, x + 31, y + 31], fill=v)
    br.save(os.path.join(TEXDIR, "gtasu_kart_paleta_brillo.png"))
    return ruta


class M:
    """Constructor de mallas con cajas pintadas con la paleta (frente = +Y)."""
    def __init__(self):
        self.bm = bmesh.new(); self.uvl = self.bm.loops.layers.uv.new()
        self.texs = []

    def caja(self, c, t, color, tex="gtasu_kart_paleta.png", uvs=None, rot_x=0.0):
        cx, cy, cz = c; sx, sy, sz = (x / 2 for x in t)
        vs = []
        for dx, dy, dz in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)):
            p = Vector((dx * sx, dy * sy, dz * sz))
            if rot_x:
                p.rotate(__import__("mathutils").Euler((rot_x, 0, 0)))
            vs.append(self.bm.verts.new(Vector((cx, cy, cz)) + p))
        caras = {"abajo": (0, 3, 2, 1), "arriba": (4, 5, 6, 7), "atras": (0, 1, 5, 4),
                 "frente": (2, 3, 7, 6), "izq": (3, 0, 4, 7), "der": (1, 2, 6, 5)}
        if tex not in self.texs:
            self.texs.append(tex)
        for nombre, idx in caras.items():
            f = self.bm.faces.new([vs[i] for i in idx]); f.material_index = self.texs.index(tex)
            if uvs and nombre in uvs:
                for lp, cc in zip(f.loops, uvs[nombre]):
                    lp[self.uvl].uv = cc
            else:
                cc = uv(color)
                for lp in f.loops:
                    lp[self.uvl].uv = cc

    def cilindro_x(self, c, r, ancho, color, seg=12, color_tapa=None):
        cx, cy, cz = c
        if "gtasu_kart_paleta.png" not in self.texs:
            self.texs.append("gtasu_kart_paleta.png")
        mi = self.texs.index("gtasu_kart_paleta.png")
        a = [self.bm.verts.new((cx - ancho / 2, cy + r * math.cos(2 * math.pi * k / seg), cz + r * math.sin(2 * math.pi * k / seg))) for k in range(seg)]
        b = [self.bm.verts.new((cx + ancho / 2, cy + r * math.cos(2 * math.pi * k / seg), cz + r * math.sin(2 * math.pi * k / seg))) for k in range(seg)]
        for k in range(seg):
            f = self.bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k])); f.material_index = mi
            for lp in f.loops:
                lp[self.uvl].uv = uv(color)
        for anillo in (a, b[::-1]):
            f = self.bm.faces.new(anillo); f.material_index = mi
            for lp in f.loops:
                lp[self.uvl].uv = uv(color_tapa or color)

    def cilindro_y(self, c, r, largo, color, seg=14, color_tapa=None):
        """Cilindro con el eje hacia atrás/adelante (rueda de auxilio colgada del portón)."""
        cx, cy, cz = c
        if "gtasu_kart_paleta.png" not in self.texs:
            self.texs.append("gtasu_kart_paleta.png")
        mi = self.texs.index("gtasu_kart_paleta.png")
        ang = [2 * math.pi * k / seg for k in range(seg)]
        a = [self.bm.verts.new((cx + r * math.cos(t), cy + largo / 2, cz + r * math.sin(t))) for t in ang]
        b = [self.bm.verts.new((cx + r * math.cos(t), cy - largo / 2, cz + r * math.sin(t))) for t in ang]
        for k in range(seg):
            f = self.bm.faces.new((a[k], b[k], b[(k + 1) % seg], a[(k + 1) % seg])); f.material_index = mi
            for lp in f.loops:
                lp[self.uvl].uv = uv(color)
        for anillo in (a, b[::-1]):
            f = self.bm.faces.new(anillo); f.material_index = mi
            for lp in f.loops:
                lp[self.uvl].uv = uv(color_tapa or color)

    def loft(self, estaciones, color, x0=0.0):
        """Carrocería redondeada: estaciones (y, medio_ancho, z_abajo, z_arriba, redondeo) de atrás hacia adelante."""
        if "gtasu_kart_paleta.png" not in self.texs:
            self.texs.append("gtasu_kart_paleta.png")
        mi = self.texs.index("gtasu_kart_paleta.png")
        anillos = []
        for y, w, zb, zt, c in estaciones:
            c = min(c, w * 0.9, (zt - zb) * 0.45)
            ct = min(c * 1.8, w * 0.9, (zt - zb) * 0.45)   # v1.1: esquinas de arriba más redondas
            pts = []
            for (cx, cz, r, a0) in ((-w + c, zb + c, c, 180), (w - c, zb + c, c, 270),
                                    (w - ct, zt - ct, ct, 0), (-w + ct, zt - ct, ct, 90)):
                for s in range(5):  # cuarto de círculo en 4 tramos
                    a = math.radians(a0 + 90 * s / 4)
                    pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
            anillos.append([self.bm.verts.new((x0 + x, y, z)) for x, z in pts])
        n = len(anillos[0])
        caras = []
        for a, b in zip(anillos, anillos[1:]):
            for k in range(n):
                caras.append(self.bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k])))
        caras.append(self.bm.faces.new(anillos[0][::-1])); caras.append(self.bm.faces.new(anillos[-1]))
        for f in caras:
            f.material_index = mi
            for lp in f.loops:
                lp[self.uvl].uv = uv(color)

    def barra(self, p0, p1, grosor, color, ancho=None):
        """Caja alargada entre dos puntos (parantes inclinados)."""
        p0, p1 = Vector(p0), Vector(p1)
        d = (p1 - p0); L = d.length; d.normalize()
        a = Vector((1, 0, 0)) if abs(d.x) < 0.9 else Vector((0, 0, 1))
        u = d.cross(a).normalized(); w = d.cross(u).normalized()
        g1, g2 = grosor / 2, (ancho or grosor) / 2
        if "gtasu_kart_paleta.png" not in self.texs:
            self.texs.append("gtasu_kart_paleta.png")
        mi = self.texs.index("gtasu_kart_paleta.png")
        vs = [self.bm.verts.new(p + u * su * g1 + w * sw * g2) for p in (p0, p1) for su, sw in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        for idx in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)):
            f = self.bm.faces.new([vs[i] for i in idx]); f.material_index = mi
            for lp in f.loops:
                lp[self.uvl].uv = uv(color)

    def panel(self, pts, color):
        """Cuadrilátero de dos caras (vidrios)."""
        if "gtasu_kart_paleta.png" not in self.texs:
            self.texs.append("gtasu_kart_paleta.png")
        mi = self.texs.index("gtasu_kart_paleta.png")
        for orden in (pts, pts[::-1]):
            f = self.bm.faces.new([self.bm.verts.new(p) for p in orden]); f.material_index = mi
            for lp in f.loops:
                lp[self.uvl].uv = uv(color)

    def objeto(self, nombre, mats):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        me = bpy.data.meshes.new(nombre); self.bm.to_mesh(me); self.bm.free()
        for t in self.texs:
            me.materials.append(mats[t])
        ob = bpy.data.objects.new(nombre, me); bpy.context.scene.collection.objects.link(ob)
        return ob


def material(nombre, ruta):
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    tn = m.node_tree.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(ruta, check_existing=True)
    m.node_tree.links.new(tn.outputs["Color"], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    return m


# ------------------------------------------------------------------ choferes (sentados; origen = asiento)
CHOFERES = {
    "toto":   {"nombre": "Don Toto", "piel": "piel_morena", "pelo": "pelo_negro", "ropa": "remera_azul", "esc": 0.8, "tipo": "hombre"},
    "rosa":   {"nombre": "Ña Rosa", "piel": "piel_clara", "pelo": "pelo_castano", "ropa": "remera_roja", "esc": 0.8, "tipo": "mujer"},
    "juancito": {"nombre": "Juancito", "piel": "piel_oscura", "pelo": "pelo_negro", "ropa": "remera_verde", "esc": 0.64, "tipo": "nino"},
    "mari":   {"nombre": "Mari", "piel": "piel_morena", "pelo": "pelo_negro", "ropa": "remera_rosa", "esc": 0.64, "tipo": "nina"},
    "kapi":   {"nombre": "Kapi'yva", "esc": 0.8, "tipo": "capibara"},
}


def chofer(m, base, info):
    x, y, z = base
    e = info["esc"]
    if info["tipo"] == "capibara":
        m.caja((x, y - 0.02, z + 0.22 * e), (0.36 * e, 0.42 * e, 0.42 * e), "capi")             # cuerpo
        m.caja((x, y + 0.12 * e, z + 0.55 * e), (0.3 * e, 0.36 * e, 0.28 * e), "capi")          # cabeza
        m.caja((x, y + 0.3 * e, z + 0.52 * e), (0.24 * e, 0.12 * e, 0.2 * e), "capi_oscuro")    # hocico
        m.caja((x, y + 0.37 * e, z + 0.55 * e), (0.14 * e, 0.03 * e, 0.07 * e), "capi_nariz")   # nariz
        for s in (-1, 1):
            m.caja((x + s * 0.1 * e, y + 0.04 * e, z + 0.72 * e), (0.07 * e, 0.06 * e, 0.06 * e), "capi_oscuro")  # orejas
            m.caja((x + s * 0.11 * e, y + 0.26 * e, z + 0.6 * e), (0.04 * e, 0.03 * e, 0.04 * e), "ojo")          # ojos
            m.caja((x + s * 0.16 * e, y + 0.18 * e, z + 0.3 * e), (0.08 * e, 0.3 * e, 0.08 * e), "capi")         # patitas al volante
        return
    piel, pelo, ropa = info["piel"], info["pelo"], info["ropa"]
    m.caja((x, y, z + 0.27 * e), (0.4 * e, 0.24 * e, 0.5 * e), ropa)                              # torso
    for s in (-1, 1):
        m.caja((x + s * 0.24 * e, y + 0.12 * e, z + 0.33 * e), (0.1 * e, 0.36 * e, 0.1 * e), ropa)    # brazos al volante
        m.caja((x + s * 0.24 * e, y + 0.32 * e, z + 0.33 * e), (0.09 * e, 0.08 * e, 0.09 * e), piel)  # manos
    m.caja((x, y + 0.01, z + 0.66 * e), (0.24 * e, 0.24 * e, 0.27 * e), piel)                      # cabeza
    for s in (-1, 1):
        m.caja((x + s * 0.06 * e, y + 0.13 * e, z + 0.69 * e), (0.04 * e, 0.01, 0.04 * e), "ojo")   # ojos
    t = info["tipo"]
    if t == "hombre":
        m.caja((x, y - 0.01, z + 0.81 * e), (0.26 * e, 0.26 * e, 0.06 * e), pelo)
        m.caja((x, y + 0.13 * e, z + 0.6 * e), (0.12 * e, 0.01, 0.03 * e), pelo)                    # bigote
    elif t == "mujer":
        m.caja((x, y - 0.02, z + 0.81 * e), (0.27 * e, 0.27 * e, 0.07 * e), pelo)
        m.caja((x, y - 0.12 * e, z + 0.6 * e), (0.28 * e, 0.06 * e, 0.42 * e), pelo)                 # pelo largo
    elif t == "nino":
        m.caja((x, y - 0.01, z + 0.82 * e), (0.27 * e, 0.27 * e, 0.06 * e), "gorra")                 # gorra
        m.caja((x, y + 0.16 * e, z + 0.8 * e), (0.24 * e, 0.12 * e, 0.02 * e), "gorra")              # visera
    elif t == "nina":
        m.caja((x, y - 0.01, z + 0.81 * e), (0.26 * e, 0.26 * e, 0.07 * e), pelo)
        for s in (-1, 1):
            m.caja((x + s * 0.17 * e, y - 0.04, z + 0.7 * e), (0.07 * e, 0.07 * e, 0.22 * e), pelo)  # coletas


# ------------------------------------------------------------------ vehículos (origen = suelo, frente +Y)
VEHICULOS = {
    "bitz": {"nombre": "Mitã", "tipo": "light", "motor": "small", "L": 2.2, "W": 1.25, "r": 0.24,
             "color": "rojo", "masa": "*1.0", "camara": "*2.6", "rgb": "0.80 0.10 0.10"},
    "rash": {"nombre": "Karumbé", "tipo": "medium", "motor": "large", "L": 2.5, "W": 1.36, "r": 0.29,
             "color": "plata", "masa": "*1.0", "camara": "*3.0", "rgb": "0.70 0.72 0.75"},
    "jailux": {"nombre": "Mbarete", "tipo": "medium", "motor": "large", "L": 2.85, "W": 1.45, "r": 0.31,
               "color": "azul", "masa": "*1.2", "camara": "*3.3", "rgb": "0.12 0.27 0.63"},
    "colectivo": {"nombre": "Colectivo", "tipo": "heavy", "motor": "large", "L": 3.6, "W": 1.65, "r": 0.33,
                  "color": "amarillo", "masa": "*1.3", "camara": "*4.0", "rgb": "0.95 0.80 0.15"},
}


# cada chofer con su vehículo (y color propio si se repite el vehículo)
ASIGNACION = [("bitz", "kapi", None), ("bitz", "mari", ("remera_rosa", "0.90 0.43 0.63")),
              ("rash", "rosa", None), ("jailux", "juancito", None), ("colectivo", "toto", None)]


def racimo(m, c, yaw, n=5):
    """Racimo de bananas: n bananas curvas en abanico, con el cabo arriba."""
    cx, cy, cz = c
    cy_, sy_ = math.cos(yaw), math.sin(yaw)

    def rot(x, y, z):
        return (cx + x * cy_ - y * sy_, cy + x * sy_ + y * cy_, cz + z)
    R, seg = 0.17, 4
    for b in range(n):
        x = (b - (n - 1) / 2) * 0.05
        abre = (b - (n - 1) / 2) * 0.12          # abanico
        pts = []
        for k in range(seg + 1):
            a = math.radians(-10 + 80 * k / seg)
            y, z = R * math.sin(a), R * (1 - math.cos(a))
            pts.append(rot(x + y * math.sin(abre), y * math.cos(abre), z * 0.8))
        for k in range(seg):
            col = "banana" if k < seg - 1 else "banana_verde"
            m.barra(pts[k], pts[k + 1], 0.05 if 0 < k < seg - 1 else 0.042, col)
        m.barra(pts[-1], (pts[-1][0], pts[-1][1], pts[-1][2] + 0.02), 0.025, "cabo")  # punta
    m.barra(rot(0, -0.02, 0.0), rot(0, -0.06, -0.02), 0.06, "cabo", ancho=0.22)     # cabo del racimo


def carroceria(clave, v, info_chofer):
    m = M()
    L, W, r, col = v["L"], v["W"], v["r"], v["color"]
    yf, yr = L / 2, -L / 2
    if clave == "bitz":
        # hatchback redondeado (auto chico de ciudad): capó corto en pendiente, parabrisas muy inclinado,
        # portón casi vertical, pilar trasero grueso, faros rasgados, luces traseras verticales
        h = W / 2
        zb = 0.17
        cuerpo = [(yr, h * 0.86, zb + 0.08, 0.66, 0.12), (yr + 0.04, h * 0.96, zb, 0.70, 0.14),
                  (yr + 0.16, h, zb, 0.71, 0.12), (0.40, h, zb, 0.67, 0.12), (0.55, h * 0.99, zb, 0.64, 0.12),
                  (0.80, h * 0.96, zb, 0.57, 0.12), (yf - 0.10, h * 0.90, zb + 0.02, 0.49, 0.12),
                  (yf - 0.02, h * 0.80, zb + 0.06, 0.42, 0.10), (yf, h * 0.66, zb + 0.10, 0.36, 0.06)]
        m.loft(cuerpo, col)
        zt = 1.18
        # techo redondeado
        m.loft([(-0.98, h * 0.80, zt - 0.06, zt, 0.05), (-0.90, h * 0.84, zt - 0.06, zt + 0.01, 0.05),
                (-0.05, h * 0.84, zt - 0.06, zt + 0.01, 0.05), (0.04, h * 0.78, zt - 0.07, zt - 0.01, 0.04)], col)
        for s_ in (-1, 1):
            xb, xr = s_ * h * 0.93, s_ * h * 0.80
            m.barra((xb * 0.98, 0.52, 0.64), (xr, 0.02, zt - 0.04), 0.07, col)                 # parante A (inclinado)
            m.barra((xb, -0.32, 0.68), (xr, -0.32, zt - 0.04), 0.09, col)                      # parante B
            m.barra((xb, -0.86, 0.69), (xr, -0.94, zt - 0.04), 0.12, col, ancho=0.20)         # pilar C grueso
            m.barra((s_ * h * 0.86, yr + 0.07, 0.68), (s_ * h * 0.78, -0.97, zt - 0.04), 0.08, col)  # marco del portón
            m.caja((s_ * h * 0.78, yr + 0.02, 0.52), (0.13, 0.04, 0.30), "luz_roja")          # luces traseras verticales
            m.caja((s_ * h * 0.80, yr + 0.03, 0.62), (0.10, 0.03, 0.10), "faro")              # reversa
            m.barra((s_ * h * 0.42, yf - 0.03, 0.42), (s_ * h * 0.84, yf - 0.20, 0.50), 0.10, "faro", ancho=0.10)  # faros rasgados
            m.caja((s_ * (h + 0.05), 0.40, 0.70), (0.08, 0.06, 0.06), "negro")                # espejos
        xa, xr2 = h * 0.90, h * 0.78
        m.panel([(-xa, 0.52, 0.645), (xa, 0.52, 0.645), (xr2, 0.03, zt - 0.03), (-xr2, 0.03, zt - 0.03)], "vidrio")   # parabrisas
        m.panel([(-h * 0.80, yr + 0.07, 0.66), (h * 0.80, yr + 0.07, 0.66), (h * 0.74, -0.96, zt - 0.04), (-h * 0.74, -0.96, zt - 0.04)], "vidrio")  # luneta
        for s_ in (-1, 1):  # ventanita trasera fija entre los pilares
            m.panel([(s_ * h * 0.95, -0.80, 0.70), (s_ * h * 0.95, -0.40, 0.70), (s_ * h * 0.82, -0.40, zt - 0.05), (s_ * h * 0.82, -0.84, zt - 0.05)], "vidrio")
        m.caja((0, yr + 0.06, zt - 0.10), (W * 0.62, 0.05, 0.08), col)                        # alerón sobre el portón
        m.caja((0, yr + 0.02, 0.62), (W * 0.62, 0.04, 0.06), col)                             # borde inferior de la luneta
        m.caja((0, yr - 0.01, 0.34), (W * 0.40, 0.03, 0.12), "gris")                          # chapa/patente
        m.caja((0, yr - 0.01, zb + 0.10), (W * 0.92, 0.05, 0.10), "negro")                    # paragolpes trasero
        m.caja((0, yf + 0.005, zb + 0.14), (W * 0.48, 0.03, 0.10), "negro")                   # toma de aire
        m.caja((0, yf - 0.035, 0.37), (W * 0.30, 0.03, 0.05), "gris")                         # parrilla fina
        for y_ in (0.62, -0.60):
            for s_ in (-1, 1):
                m.caja((s_ * (h + 0.003), y_, zb + 0.24), (0.01, 0.62, 0.01), "gris")         # línea de puertas
        asiento = (-W * 0.2, -0.22, zb + 0.08)
    elif clave == "rash":
        z0, z1 = r * 0.9, r * 0.9 + 0.5
        m.caja((0, 0, (z0 + z1) / 2), (W, L, z1 - z0), col)
        m.caja((0, -0.2, z1 + 0.55), (W * 0.94, 1.6, 0.07), col)
        for x in (-W * 0.44, W * 0.44):
            for y in (0.58, -0.98):
                m.caja((x, y, z1 + 0.27), (0.07, 0.08, 0.54), col)
        m.caja((0, -0.2, z1 + 0.62), (W * 0.7, 1.2, 0.04), "negro")                    # barras de techo
        m.cilindro_y((0, yr - 0.09, z1 + 0.05), 0.26, 0.16, "negro")                   # rueda de auxilio, de pie en el portón
        m.cilindro_y((0, yr - 0.10, z1 + 0.05), 0.15, 0.17, "llanta", seg=10)            # llanta
        m.caja((0, yr - 0.005, z1 + 0.05), (0.12, 0.02, 0.12), "gris")                   # soporte
        asiento = (-W * 0.21, 0.05, z0 + 0.12)
    elif clave == "jailux":
        z0, z1 = r * 0.9, r * 0.9 + 0.5
        m.caja((0, 0.55, (z0 + z1) / 2), (W, L - 1.1, z1 - z0), col)                  # trompa y cabina
        m.caja((0, -0.85, z0 + 0.06), (W, 1.15, 0.12), "gris")                          # piso de la caja
        for x in (-W / 2 + 0.04, W / 2 - 0.04):
            m.caja((x, -0.85, z0 + 0.28), (0.08, 1.15, 0.44), col)                     # barandas
        m.caja((0, yr + 0.04, z0 + 0.28), (W, 0.08, 0.44), col)                        # compuerta
        m.caja((0, -0.25, z1 + 0.28), (W, 0.08, 0.56), col)                            # pared trasera de la cabina
        m.caja((0, 0.22, z1 + 0.55), (W * 0.94, 0.95, 0.07), col)
        for x in (-W * 0.44, W * 0.44):
            m.caja((x, 0.68, z1 + 0.27), (0.07, 0.08, 0.54), col)
        m.caja((0, yf + 0.03, z0 + 0.18), (W * 1.02, 0.1, 0.16), "negro")              # paragolpes
        # carga: bananas para el mercado (racimos apilados y un cajón)
        zc = z0 + 0.12
        m.caja((W * 0.24, -1.12, zc + 0.14), (0.5, 0.42, 0.28), "madera")              # cajón
        for x_ in (W * 0.08, W * 0.40):
            m.caja((x_, -1.12, zc + 0.29), (0.04, 0.42, 0.02), "cabo")                # listones
        pila = [(-W * 0.22, -0.55, zc, 0.3), (-W * 0.22, -0.95, zc, -0.2), (-W * 0.18, -1.25, zc, 0.9),
                (W * 0.20, -0.58, zc, -0.4), (W * 0.24, -1.12, zc + 0.28, 0.2), (W * 0.05, -0.90, zc, 1.9),
                (-W * 0.10, -0.78, zc + 0.14, 1.4), (W * 0.05, -0.62, zc + 0.13, 2.6), (-W * 0.20, -1.10, zc + 0.13, -1.1),
                (W * 0.18, -0.85, zc + 0.15, 0.7), (-W * 0.05, -1.00, zc + 0.27, 2.2), (W * 0.02, -0.70, zc + 0.28, -0.6),
                (-W * 0.25, -0.70, zc + 0.27, 1.0), (W * 0.22, -1.10, zc + 0.42, -1.3), (-W * 0.02, -0.85, zc + 0.40, 0.4)]
        for (x_, y_, z_, g_) in pila:
            racimo(m, (x_, y_, z_), g_)
        asiento = (-W * 0.21, 0.15, z0 + 0.12)
    else:  # colectivo: cajón alto con los colores de la línea
        z0, z1 = r * 0.9, r * 0.9 + 1.55
        atlas = "gtasu_colectivo_1.png"
        lado = ((0, 0.5), (1, 0.5), (1, 1), (0, 1))
        m.caja((0, -0.25, (z0 + z1) / 2), (W, L - 0.5, z1 - z0), col, tex=atlas,
               uvs={"izq": lado, "der": ((1, 0.5), (0, 0.5), (0, 1), (1, 1)),
                    "atras": ((0.25, 0), (0.5, 0), (0.5, 0.5), (0.25, 0.5)),
                    "arriba": ((0.5, 0), (0.7, 0), (0.7, 0.5), (0.5, 0.5)),
                    "frente": ((0.5, 0), (0.7, 0), (0.7, 0.5), (0.5, 0.5)),
                    "abajo": ((0.5, 0), (0.7, 0), (0.7, 0.5), (0.5, 0.5))})
        m.caja((0, yf - 0.25, z0 + 0.3), (W, 0.5, 0.6), col)                            # trompa baja
        m.caja((0, yf - 0.25, z1 - 0.04), (W, 0.5, 0.08), col)                          # techo de la cabina
        for x in (-W * 0.46, W * 0.46):
            m.caja((x, yf - 0.05, (z0 + 0.6 + z1) / 2), (0.08, 0.08, z1 - z0 - 0.6), col)  # parantes del frente
        m.caja((0, yf + 0.01, z0 + 0.42), (W * 0.6, 0.02, 0.14), "negro")               # parrilla
        m.caja((0, yf + 0.01, z1 - 0.16), (W * 0.5, 0.02, 0.14), "negro")               # cartel de línea
        asiento = (-W * 0.24, yf - 0.62, z0 + 0.62)
    # faros y luces traseras
    zf = r * 0.9 + 0.25
    for s in (-1, 1) if clave != "bitz" else ():
        m.caja((s * W * 0.33, yf + 0.005, zf), (0.18, 0.02, 0.1), "faro")
        m.caja((s * W * 0.38, yr - 0.005, zf), (0.14, 0.02, 0.1), "luz_roja")
    # volante y asiento
    ax, ay, az = asiento
    m.caja((ax, ay - 0.08, az + 0.18), (0.42, 0.12, 0.42), "asiento")
    m.caja((ax, ay + 0.45, az + 0.42), (0.3, 0.04, 0.3), "negro")
    chofer(m, (ax, ay, az + 0.1), info_chofer)
    return m


def rueda(v):
    m = M()
    ancho = 0.2 if v["L"] < 3 else 0.24
    m.cilindro_x((0, 0, 0), v["r"], ancho, "negro", seg=14, color_tapa="negro")
    m.cilindro_x((0, 0, 0), v["r"] * 0.55, ancho + 0.02, "llanta", seg=10)       # llanta
    return m


def texturas_haz(carpeta):
    """Haz de luz (aditivo: negro = no suma nada) y foco encendido, en la carpeta del kart."""
    w, h = 64, 256
    img = Image.new("RGB", (w, h))
    px = img.load()
    for y in range(h):
        lejos = y / (h - 1)                       # 0 = pegado al paragolpes, 1 = punta del haz
        for x in range(w):
            borde = abs(x / (w - 1) - 0.5) * 2    # 0 = centro, 1 = borde
            k = max(0.0, 1 - lejos) ** 1.2 * max(0.0, 1 - borde ** 2.2) * 0.85
            if lejos < 0.04:
                k *= lejos / 0.04                 # sin corte duro junto al auto
            px[x, h - 1 - y] = (int(255 * k), int(236 * k), int(190 * k))
    img.save(os.path.join(carpeta, "gtasu_haz.png"))
    Image.new("RGB", (8, 8), (255, 250, 225)).save(os.path.join(carpeta, "gtasu_faro_on.png"))
    with open(os.path.join(carpeta, "materials.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n<materials>\n'
                '  <material name="gtasu_haz.png" shader="additive" clampu="Y" clampv="Y" disable-z-write="Y"/>\n'
                '  <material name="gtasu_faro_on.png" shader="unlit"/>\n'
                '  <material name="gtasu_kart_paleta.png" gloss-map="gtasu_kart_paleta_brillo.png"/>\n'
                '</materials>\n')


def haz(v, carpeta, mats_haz):
    """Malla de los faros encendidos: el haz sobre la calle y los dos focos brillando."""
    m = M()
    m.texs = ["gtasu_haz.png", "gtasu_faro_on.png"]
    L, W, r = v["L"], v["W"], v["r"]
    yf = L / 2
    y0, y1, z = yf + 0.05, yf + 10.0, 0.07
    esq = ((-0.55, y0, z), (0.55, y0, z), (2.6, y1, z), (-2.6, y1, z))
    uvs = ((0, 0), (1, 0), (1, 1), (0, 1))
    for orden in ((0, 1, 2, 3), (3, 2, 1, 0)):  # dos caras: se ve aunque se invierta la normal
        f = m.bm.faces.new([m.bm.verts.new(esq[k]) for k in orden]); f.material_index = 0
        for lp, k in zip(f.loops, orden):
            lp[m.uvl].uv = uvs[k]
    zf = r * 0.9 + 0.25
    for sx in (-1, 1):
        m.caja((sx * W * 0.33, yf + 0.02, zf), (0.2, 0.03, 0.11), "faro", tex="gtasu_faro_on.png",
               uvs={k: ((0.5, 0.5),) * 4 for k in ("abajo", "arriba", "atras", "frente", "izq", "der")})
    return m


def pulir(ob, bisel=0.035, oclusion=True):
    """v1.1: bordes redondeados (bisel) y sombreado por altura en colores de vértice
    (abajo más oscuro, techo más claro, caras que miran al piso en sombra): el motor
    multiplica la textura por ese color y el vehículo deja de verse como una caja."""
    for o in bpy.context.scene.objects:
        o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    md = ob.modifiers.new("bisel", "BEVEL")
    md.width = bisel; md.segments = 3; md.limit_method = "ANGLE"; md.angle_limit = math.radians(30)
    md.miter_outer = "MITER_ARC"
    bpy.ops.object.modifier_apply(modifier=md.name)
    me = ob.data
    if not oclusion:
        return
    zs = [v.co.z for v in me.vertices]
    z0, z1 = min(zs), max(zs)
    alto = max(0.01, z1 - z0)
    capa = me.vertex_colors.new(name="sombreado")
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index]
            f = 0.58 + 0.42 * min(1.0, (v.co.z - z0) / (alto * 0.75))
            if v.normal.z < -0.4:
                f *= 0.65
            capa.data[li].color = (f, f, f, 1.0)


def exportar(ob, ruta):
    for o in bpy.context.scene.objects:
        o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.screen.spm_export(localsp=True, filepath=ruta, selection_type="selected", export_tangent=False)


def sombra(ruta, W, L):
    img = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([18, 8, 110, 120], fill=(0, 0, 0, 170))
    img.filter(ImageFilter.GaussianBlur(8)).save(ruta)


def icono(objs, ruta):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.samples = 16; sc.cycles.use_denoising = False
    sc.render.resolution_x = sc.render.resolution_y = 256
    sc.render.film_transparent = True
    if not sc.world:
        sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.8, 0.85, 0.9, 1)
    if "sol_icono" not in bpy.data.objects:
        sl = bpy.data.objects.new("sol_icono", bpy.data.lights.new("sol_icono", "SUN"))
        sl.data.energy = 4; sl.rotation_euler = (0.8, 0.1, 0.6); sc.collection.objects.link(sl)
        cd = bpy.data.cameras.new("cam_icono"); cd.type = "ORTHO"
        cam = bpy.data.objects.new("cam_icono", cd); sc.collection.objects.link(cam); sc.camera = cam
    cam = bpy.data.objects["cam_icono"]
    tam = max(max(o.dimensions) for o in objs)
    cam.data.ortho_scale = tam * 1.25
    cam.location = Vector((tam * 1.6, tam * 1.7, tam * 1.2))
    if os.environ.get("VISTA_ATRAS"):  # para revisar la carga: desde atrás y arriba, como la cámara del juego
        cam.location = Vector((tam * 0.5, -tam * 1.8, tam * 1.3))
    cam.rotation_euler = (Vector((0, 0, tam * 0.25)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    for o in bpy.context.scene.objects:
        o.hide_render = o.type == "MESH" and o not in objs
    sc.render.filepath = ruta
    bpy.ops.render.render(write_still=True)


def main():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    ruta_pal = crear_paleta()
    mats = {"gtasu_kart_paleta.png": material("gtasu_kart_paleta", ruta_pal)}
    col_atlas = os.path.join(TEXDIR, "gtasu_colectivo_1.png")
    if not os.path.exists(col_atlas):  # el atlas del colectivo se genera con las texturas de la pista
        src = os.path.join(ASSETS, "tracks", "asu_villamorra", "gtasu_colectivo_1.png")
        shutil.copy(src, col_atlas)
    mats["gtasu_colectivo_1.png"] = material("gtasu_colectivo_1", col_atlas)
    hechos = 0
    for vk, ck, color in ASIGNACION:
        v, c = dict(VEHICULOS[vk]), CHOFERES[ck]
        if color:
            v["color"], v["rgb"] = color
        if True:
            ident = "gtasu_%s_%s" % (vk, ck)
            if SOLO and ident not in SOLO:
                continue
            carpeta = os.path.join(KARTS, ident)
            os.makedirs(carpeta, exist_ok=True)
            cuerpo = carroceria(vk, v, c).objeto(ident, mats)
            pulir(cuerpo)
            exportar(cuerpo, os.path.join(carpeta, "cuerpo.spm"))
            rd = rueda(v).objeto(ident + "_rueda", mats)
            pulir(rd, bisel=0.025, oclusion=False)
            exportar(rd, os.path.join(carpeta, "rueda.spm"))
            texturas_haz(carpeta)
            mats_haz = {t: material(os.path.splitext(t)[0] + "_" + ident, os.path.join(carpeta, t))
                        for t in ("gtasu_haz.png", "gtasu_faro_on.png")}
            hz = haz(v, carpeta, mats_haz).objeto(ident + "_haz", mats_haz)
            exportar(hz, os.path.join(carpeta, "haz.spm"))
            bpy.data.objects.remove(hz, do_unlink=True)
            # ícono: carrocería + 4 ruedas en su lugar
            L, W, r = v["L"], v["W"], v["r"]
            wx, wzf, wzr = W / 2 - 0.08, L / 2 - r - 0.18, -L / 2 + r + 0.18
            copias = []
            for (x, y) in ((-wx, wzf), (wx, wzf), (-wx, wzr), (wx, wzr)):
                cp = rd.copy(); cp.location = (x, y, r); bpy.context.scene.collection.objects.link(cp); copias.append(cp)
            icono([cuerpo] + copias, os.path.join(carpeta, "icono.png"))
            for cp in copias:
                bpy.data.objects.remove(cp, do_unlink=True)
            bpy.data.objects.remove(cuerpo, do_unlink=True); bpy.data.objects.remove(rd, do_unlink=True)
            sombra(os.path.join(carpeta, "sombra.png"), W, L)
            nombre = "%s - %s" % (c["nombre"], v["nombre"])
            fx = lambda x, y, z: "%.3f %.3f %.3f" % (x, y, z)
            xml = f'''<?xml version="1.0"?>
<!-- KartSuncion: generado por scripts/vehiculos.py -->
<kart name              = "{nombre}"
      version           = "3"
      model-file        = "cuerpo.spm"
      icon-file         = "icono.png"
      minimap-icon-file = "icono.png"
      shadow-file       = "sombra.png"
      type              = "{v['tipo']}"
      groups            = "KartSuncion"
      rgb               = "{v['rgb']}" >
  <sounds engine = "{v['motor']}"/>
  <wheels damping-relaxation="35" damping-compression="15">
    <front-left  position = "{fx(-wx, r, wzf)}" model = "rueda.spm"/>
    <front-right position = "{fx(wx, r, wzf)}" model = "rueda.spm"/>
    <rear-left   position = "{fx(-wx, r, wzr)}" model = "rueda.spm"/>
    <rear-right  position = "{fx(wx, r, wzr)}" model = "rueda.spm"/>
  </wheels>
  <nitro-emitter>
    <nitro-emitter-a position = "{fx(W * 0.3, r * 1.2, -L / 2 - 0.05)}" />
    <nitro-emitter-b position = "{fx(-W * 0.3, r * 1.2, -L / 2 - 0.05)}" />
  </nitro-emitter>
  <exhaust file="kart_exhaust.xml"/>
  <!-- faros: el motor los enciende solo en pistas de noche (luz real en el jugador) -->
  <headlights>
    <object type="mesh" model="haz.spm" position="0 0 0" rotation="0 0 0" scale="1 1 1"/>
    <object type="point" position = "{fx(0, 0.9, L / 2 + 3.0)}" color="255 244 220" radius="12" energy="14"/>
    <object type="point" position = "{fx(0, 1.2, L / 2 + 10.0)}" color="255 244 220" radius="16" energy="18"/>
  </headlights>
  <!-- física propia del vehículo -->
  <mass value="{v['masa']}" />
  <camera distance="{v['camara']}" forward-up-angle="8" backward-up-angle="10" />
</kart>
'''
            open(os.path.join(carpeta, "kart.xml"), "w", encoding="utf-8").write(xml)
            hechos += 1
            print("KART", ident, nombre)
    print("KARTS OK", hechos)


main()
