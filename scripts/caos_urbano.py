"""
KartSuncion - Caos urbano: colectivos parados, perros, peatones, autos y motos.

Lo usa blender_pista.py. Fabrica modelos low-poly en Blender, los exporta como
.spm a la carpeta de la pista y devuelve los <object> animados para scene.xml.

Los objetos animados con interaction="static" son cuerpos cinemáticos en el
motor: se mueven según la animación y empujan/frenan a los karts al chocar.

Convenciones de STK en scene.xml: xyz = (x, altura, y_blender);
hpr = (0, -rotZ_grados, 0); curvas LocX = x, LocZ = y_blender, LocY = altura,
RotY = -rotZ_grados; tiempo = (frame - 1) / 25.
"""
import math, os, random
import bpy, bmesh
from mathutils import Vector

FPS = 25.0
PALETA_N = 8  # celdas por lado en gtasu_paleta.png

# índices de color en la paleta (ver texturas_gtasu.py)
PERRO = [0, 1, 2, 3, 4, 5, 6, 7]
ROPA = list(range(8, 16))
PIEL = [16, 17, 18, 19]
PELO = [20, 21, 22, 23]
AUTO = [24, 25, 26, 27, 28, 29, 30, 31]
RUEDA, VIDRIO, FARO = 32, 33, 34
LLANTA = 36  # gris claro de la paleta (ver texturas_gtasu.py)
# chocar una moto te da un vuelco (como una bomba) y te frena; no te arrastra como un camión
MOTO_CHOQUE = 'explode="Y"'
# peatones y perros salen volando y el vehículo pierde velocidad (motor KartSuncion)
ATROPELLABLE = 'atropellable="Y"'
MASA_AUTO, MASA_CAMION = 550.0, 1300.0  # kg (los karts pesan ~250-450)


def uv_celda(k):
    x, y = (k % PALETA_N + 0.5) / PALETA_N, (k // PALETA_N + 0.5) / PALETA_N
    return (x, 1.0 - y)


class Modelo:
    """Pequeño constructor de mallas a base de cajas, pintadas con la paleta."""
    def __init__(self):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new()
        self.texs = []

    def caja(self, centro, tam, color, tex="gtasu_paleta.png", uvs_caras=None):
        cx, cy, cz = centro; sx, sy, sz = (t / 2 for t in tam)
        v = [self.bm.verts.new((cx + dx * sx, cy + dy * sy, cz + dz * sz))
             for dx, dy, dz in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
                                (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))]
        caras = {"abajo": (0, 3, 2, 1), "arriba": (4, 5, 6, 7), "izq": (0, 1, 5, 4),
                 "der": (2, 3, 7, 6), "atras": (3, 0, 4, 7), "frente": (1, 2, 6, 5)}
        if tex not in self.texs:
            self.texs.append(tex)
        for nombre, idx in caras.items():
            f = self.bm.faces.new([v[i] for i in idx])
            f.material_index = self.texs.index(tex)
            if uvs_caras and nombre in uvs_caras:
                for lp, c in zip(f.loops, uvs_caras[nombre]):
                    lp[self.uv].uv = c
            else:
                c = uv_celda(color)
                for lp in f.loops:
                    lp[self.uv].uv = c

    def prisma(self, centro, largo_ab, largo_ar, ancho_ab, ancho_ar, alto, color, adelanto=0.0):
        """Tronco de pirámide a lo largo de X (cabinas con parabrisas inclinados).
        adelanto: corre la cara de arriba hacia +X."""
        cx, cy, cz = centro
        ab = [(cx + dx * largo_ab / 2, cy + dy * ancho_ab / 2, cz) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        ar = [(cx + adelanto + dx * largo_ar / 2, cy + dy * ancho_ar / 2, cz + alto) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        v = [self.bm.verts.new(p) for p in ab + ar]
        if "gtasu_paleta.png" not in self.texs:
            self.texs.append("gtasu_paleta.png")
        c = uv_celda(color)
        for idx in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            f = self.bm.faces.new([v[i] for i in idx])
            f.material_index = self.texs.index("gtasu_paleta.png")
            for lp in f.loops:
                lp[self.uv].uv = c

    def rueda(self, centro, r, ancho, seg=10):
        """Rueda cilíndrica (eje Y) con llanta clara."""
        cx, cy, cz = centro
        if "gtasu_paleta.png" not in self.texs:
            self.texs.append("gtasu_paleta.png")
        mi = self.texs.index("gtasu_paleta.png")
        for rr, aa, col in ((r, ancho, RUEDA), (r * 0.55, ancho + 0.02, LLANTA)):
            a = [self.bm.verts.new((cx + rr * math.cos(2 * math.pi * k / seg), cy - aa / 2, cz + rr * math.sin(2 * math.pi * k / seg))) for k in range(seg)]
            b = [self.bm.verts.new((cx + rr * math.cos(2 * math.pi * k / seg), cy + aa / 2, cz + rr * math.sin(2 * math.pi * k / seg))) for k in range(seg)]
            caras = [self.bm.faces.new((a[k], a[(k + 1) % seg], b[(k + 1) % seg], b[k])) for k in range(seg)]
            caras += [self.bm.faces.new(a[::-1]), self.bm.faces.new(b)]
            for f in caras:
                f.material_index = mi
                for lp in f.loops:
                    lp[self.uv].uv = uv_celda(col)

    def exportar(self, nombre, carpeta, mats):
        bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        me = bpy.data.meshes.new(nombre)
        self.bm.to_mesh(me); self.bm.free()
        for t in self.texs:
            me.materials.append(mats(t))
        ob = bpy.data.objects.new(nombre, me)
        bpy.context.scene.collection.objects.link(ob)
        for o in bpy.context.scene.objects:
            o.select_set(False)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        archivo = nombre + ".spm"
        bpy.ops.screen.spm_export(localsp=True, filepath=os.path.join(carpeta, archivo),
                                  selection_type="selected", export_tangent=False)
        bpy.data.objects.remove(ob, do_unlink=True)
        return archivo


# ------------------------------------------------------------------ modelos (frente = +X)
def perro(color):
    m = Modelo()
    m.caja((0, 0, 0.47), (0.72, 0.26, 0.28), color)                  # cuerpo
    for x in (-0.26, 0.26):
        for y in (-0.09, 0.09):
            m.caja((x, y, 0.17), (0.08, 0.08, 0.34), color)            # patas
    m.caja((0.42, 0, 0.66), (0.24, 0.2, 0.22), color)                  # cabeza
    m.caja((0.57, 0, 0.62), (0.12, 0.12, 0.1), 2)                      # hocico
    for y in (-0.07, 0.07):
        m.caja((0.4, y, 0.8), (0.06, 0.05, 0.1), color)                # orejas
    m.caja((-0.43, 0, 0.6), (0.2, 0.05, 0.05), color)                  # cola
    return m


def peaton(ropa, pantalon, piel, pelo):
    m = Modelo()
    for y in (-0.1, 0.1):
        m.caja((0, y, 0.43), (0.16, 0.15, 0.86), pantalon)             # piernas
    m.caja((0, 0, 1.15), (0.24, 0.44, 0.6), ropa)                      # torso
    for y in (-0.28, 0.28):
        m.caja((0, y, 1.12), (0.12, 0.11, 0.58), ropa)                 # brazos
    m.caja((0, 0, 1.58), (0.22, 0.2, 0.25), piel)                      # cabeza
    m.caja((-0.02, 0, 1.73), (0.24, 0.22, 0.07), pelo)                 # pelo
    return m


def moto(color, ropa, casco):
    m = Modelo()
    for x in (-0.65, 0.65):
        m.rueda((x, 0, 0.29), 0.29, 0.12)                 # ruedas
    m.caja((0, 0, 0.6), (1.2, 0.3, 0.3), color)                        # cuerpo
    m.caja((0.62, 0, 0.9), (0.1, 0.6, 0.06), RUEDA)                    # manubrio
    m.caja((-0.1, 0, 1.1), (0.3, 0.4, 0.55), ropa)                     # piloto
    m.caja((-0.1, 0, 1.5), (0.3, 0.3, 0.3), casco)                     # casco
    for y in (-0.15, 0.15):
        m.caja((0.1, y, 0.72), (0.5, 0.12, 0.14), ropa)                # piernas
    return m


def motocarro(color, ropa, casco, carga, toldo=None):
    """Motocarro: adelante moto (una rueda, manubrio, piloto), atrás caja de carga sobre dos
    ruedas. Típico de Asunción para repartir. carga: "cajas", "garrafas" o "bananas"."""
    m = Modelo()
    m.rueda((1.15, 0, 0.27), 0.27, 0.12)                 # rueda delantera
    for y in (-0.62, 0.62):
        m.rueda((-0.75, y, 0.27), 0.27, 0.14)            # ruedas traseras
    m.caja((1.05, 0, 0.68), (0.12, 0.1, 0.62), RUEDA)                  # horquilla
    m.caja((1.0, 0, 1.02), (0.1, 0.7, 0.06), RUEDA)                    # manubrio
    m.caja((0.62, 0, 0.62), (0.75, 0.42, 0.34), color)                 # tanque y cuerpo
    m.caja((1.12, 0, 0.9), (0.1, 0.36, 0.22), color)                   # frente
    m.caja((1.18, 0, 0.92), (0.03, 0.18, 0.1), FARO)                   # farol
    m.caja((0.42, 0, 1.12), (0.3, 0.42, 0.55), ropa)                   # piloto
    m.caja((0.42, 0, 1.52), (0.3, 0.3, 0.3), casco)                    # casco
    for y in (-0.15, 0.15):
        m.caja((0.62, y, 0.84), (0.45, 0.12, 0.14), ropa)              # piernas
    # caja de carga
    m.caja((-0.62, 0, 0.6), (1.5, 1.32, 0.08), RUEDA)                  # piso
    for y in (-0.63, 0.63):
        m.caja((-0.62, y, 0.84), (1.5, 0.06, 0.42), color)             # barandas
    for x in (-1.35, 0.11):
        m.caja((x, 0, 0.84), (0.06, 1.32, 0.42), color)                # frente y compuerta
    if carga == "cajas":       # cajas de cartón apiladas
        for (x, y, z) in ((-1.0, -0.3, 0.84), (-1.0, 0.3, 0.84), (-0.4, -0.3, 0.84), (-0.4, 0.3, 0.84),
                          (-0.7, 0.0, 1.32), (-0.2, 0.2, 1.32)):
            m.caja((x, y, z), (0.52, 0.52, 0.46), 23)
    elif carga == "garrafas":  # garrafas de gas naranja
        for x in (-1.1, -0.75, -0.4, -0.05):
            for y in (-0.38, 0.0, 0.38):
                m.caja((x, y, 0.92), (0.3, 0.3, 0.55), 35)
                m.caja((x, y, 1.25), (0.12, 0.12, 0.1), 36)
    else:                      # bananas a granel
        for (x, y) in ((-1.0, -0.3), (-1.0, 0.3), (-0.6, 0.0), (-0.3, -0.3), (-0.3, 0.3), (-0.65, -0.45), (-0.65, 0.45)):
            m.caja((x, y, 0.9), (0.42, 0.34, 0.36), 31)
        m.caja((-0.65, 0, 1.12), (0.9, 0.7, 0.3), 31)
    if toldo is not None:      # toldo de lona sobre la carga
        for x in (-1.32, 0.08):
            for y in (-0.6, 0.6):
                m.caja((x, y, 1.35), (0.05, 0.05, 1.1), RUEDA)
        m.caja((-0.62, 0, 1.92), (1.6, 1.42, 0.05), toldo)
    return m


def auto(color, volt=False):
    """Sedán de calle (v1.2): capó, cabina con parabrisas y luneta inclinados, ruedas redondas."""
    m = Modelo()
    for x in (-1.3, 1.3):
        for y in (-0.8, 0.8):
            m.rueda((x, y, 0.33), 0.33, 0.22)
    m.caja((0, 0, 0.66), (4.1, 1.75, 0.56), color)                     # carrocería
    m.prisma((-0.25, 0, 0.94), 2.3, 1.25, 1.66, 1.42, 0.52, VIDRIO, adelanto=-0.1)  # cabina vidriada
    m.prisma((-0.35, 0, 1.45), 1.27, 1.2, 1.44, 1.38, 0.04, color)    # techo
    for x in (-0.95, 0.5):                                             # parantes
        for y in (-0.78, 0.78):
            m.caja((x, y, 1.18), (0.07, 0.06, 0.5), color)
    m.caja((2.06, 0, 0.5), (0.08, 1.8, 0.2), RUEDA)                    # paragolpes
    m.caja((-2.06, 0, 0.5), (0.08, 1.8, 0.2), RUEDA)
    m.caja((2.07, 0, 0.72), (0.03, 0.6, 0.12), RUEDA)                  # parrilla
    for y in (-0.62, 0.62):
        m.caja((2.06, y, 0.78), (0.04, 0.34, 0.14), FARO)
        m.caja((-2.06, y, 0.8), (0.04, 0.3, 0.14), 8)                  # luces traseras (rojo de la paleta)
    for y in (-0.92, 0.92):
        m.caja((0.62, y, 0.98), (0.1, 0.1, 0.08), color)               # espejos
    if volt:  # calcomanía en ambas puertas delanteras
        lleno = ((0, 0), (1, 0), (1, 1), (0, 1))
        borde = {c: ((0.02, 0.5), (0.03, 0.5), (0.03, 0.52), (0.02, 0.52)) for c in ("arriba", "abajo", "frente", "atras")}
        for y, cara in ((-0.885, "izq"), (0.885, "der")):
            uvs = dict(borde); uvs[cara] = lleno  # v1.2: en los dos lados se lee al derecho
            m.caja((0.45, y, 0.78), (1.0, 0.02, 0.5), 0, tex="gtasu_volt.png", uvs_caras=uvs)
    return m


def camion(cabina, carga):
    """Camión de reparto: cabina + caja de carga, 7.5 x 2.4 x 3.2 m."""
    m = Modelo()
    for x in (-2.4, -1.2, 2.3):
        for y in (-1.0, 1.0):
            m.rueda((x, y, 0.45), 0.45, 0.3)
    m.caja((0, 0, 0.75), (7.4, 1.9, 0.3), RUEDA)                      # chasis
    m.caja((2.75, 0, 1.6), (1.9, 2.3, 1.9), cabina)                    # cabina
    m.caja((3.45, 0, 1.95), (0.5, 2.1, 0.9), VIDRIO)                   # parabrisas
    m.caja((-0.9, 0, 2.05), (5.4, 2.4, 2.6), carga)                    # caja
    for y in (-0.8, 0.8):
        m.caja((3.72, y, 1.0), (0.04, 0.3, 0.18), FARO)
    return m


def colectivo(tex):
    """Colectivo viejo: 11.5 x 2.5 x 3 m. Atlas: lado arriba, frente/trasera/techo abajo."""
    m = Modelo()
    lado = ((0, 0.5), (1, 0.5), (1, 1), (0, 1))
    frente = ((0, 0), (0.25, 0), (0.25, 0.5), (0, 0.5))
    trasera = ((0.25, 0), (0.5, 0), (0.5, 0.5), (0.25, 0.5))
    techo = ((0.5, 0), (0.7, 0), (0.7, 0.5), (0.5, 0.5))
    m.caja((0, 0, 1.85), (11.5, 2.5, 2.9), 0, tex=tex,
           uvs_caras={"izq": lado, "der": lado, "frente": frente, "atras": trasera,
                      "arriba": techo, "abajo": techo})
    rueda = {c: ((0.75, 0.05), (0.95, 0.05), (0.95, 0.45), (0.75, 0.45))
             for c in ("izq", "der", "frente", "atras", "arriba", "abajo")}
    for x in (-3.6, 3.4):
        for y in (-1.15, 1.15):
            m.caja((x, y, 0.5), (1.0, 0.35, 1.0), 0, tex=tex, uvs_caras=rueda)
    return m


# ------------------------------------------------------------------ cosas de la vereda (v1.2)
def ronda_terere(silla, conservadora):
    """Ronda de tereré en la vereda: sillas de plástico, conservadora con el termo y la guampa."""
    m = Modelo()
    for k, (x, y) in enumerate(((0.0, -0.75), (0.7, 0.1), (-0.7, 0.2))):
        m.caja((x, y, 0.42), (0.46, 0.46, 0.05), silla)                    # asiento
        m.caja((x - 0.2 if k else x, y if k else y - 0.2, 0.7), (0.06 if k else 0.46, 0.46 if k else 0.06, 0.55), silla)  # respaldo
        for dx in (-0.19, 0.19):
            for dy in (-0.19, 0.19):
                m.caja((x + dx, y + dy, 0.2), (0.04, 0.04, 0.4), silla)    # patas
    m.caja((0, 0, 0.2), (0.55, 0.38, 0.4), conservadora)                  # conservadora
    m.caja((0, 0, 0.42), (0.57, 0.40, 0.05), 10)                          # tapa blanca
    m.caja((0.1, 0, 0.62), (0.13, 0.13, 0.35), 13)                        # termo verde
    m.caja((-0.12, 0.05, 0.52), (0.09, 0.09, 0.14), 23)                   # guampa
    return m


def sombrilla(color):
    m = Modelo()
    m.caja((0, 0, 1.1), (0.05, 0.05, 2.2), 36)                            # palo
    m.prisma((0, 0, 2.05), 2.0, 0.15, 2.0, 0.15, 0.35, color)             # lona
    m.caja((0, 0, 0.05), (0.4, 0.4, 0.1), 27)                             # base
    m.caja((0.4, 0.2, 0.4), (0.9, 0.6, 0.05), 10)                         # mesita
    m.caja((0.4, 0.2, 0.2), (0.05, 0.05, 0.4), 36)
    for k, c in enumerate((13, 31, 8)):
        m.caja((0.15 + 0.22 * k, 0.2, 0.52), (0.14, 0.14, 0.2), c)        # frascos de yuyos
    return m


def cajones_cerveza(color):
    m = Modelo()
    for k, (x, y, z) in enumerate(((0, 0, 0.15), (0.5, 0, 0.15), (0, 0.4, 0.15), (0.25, 0.2, 0.45), (0.5, 0.4, 0.15))):
        m.caja((x, y, z), (0.45, 0.33, 0.3), color)
        for bx in (-0.12, 0.0, 0.12):
            m.caja((x + bx, y, z + 0.2), (0.06, 0.06, 0.12), 23)           # botellas
    return m


def bolsas_basura():
    m = Modelo()
    for x, y, t in ((0, 0, 0.55), (0.45, 0.1, 0.48), (0.2, 0.45, 0.5), (0.25, 0.2, 0.42)):
        m.prisma((x, y, 0), t, t * 0.55, t, t * 0.55, t * 0.9, 11)        # bolsa negra
        m.caja((x, y, t * 0.95), (0.08, 0.08, 0.1), 11)                   # nudo
    m.caja((-0.5, 0.1, 0.45), (0.06, 0.06, 0.9), 36)                       # canasto de basura
    m.caja((-0.5, 0.1, 0.95), (0.5, 0.5, 0.06), 36)
    return m


def parada():
    """Parada de colectivo: caño con el cartel azul y un banquito de madera."""
    m = Modelo()
    m.caja((0, 0, 1.25), (0.07, 0.07, 2.5), 36)
    m.caja((0, 0, 2.35), (0.04, 0.6, 0.4), 25)                            # cartel azul
    m.caja((0.025, 0, 2.35), (0.01, 0.45, 0.08), 10)                      # franja blanca
    m.caja((-0.6, 0, 0.45), (0.4, 1.6, 0.06), 23)                         # banco
    for y in (-0.7, 0.7):
        m.caja((-0.6, y, 0.22), (0.35, 0.06, 0.44), 36)
    return m


def moto_estacionada(color):
    m = Modelo()
    for x in (-0.65, 0.65):
        m.rueda((x, 0, 0.29), 0.29, 0.12)
    m.caja((0, 0, 0.6), (1.2, 0.3, 0.3), color)                           # cuerpo
    m.caja((-0.15, 0, 0.82), (0.7, 0.28, 0.12), 27)                       # asiento
    m.caja((0.62, 0, 0.9), (0.1, 0.6, 0.06), RUEDA)                       # manubrio
    m.caja((0.62, 0, 0.75), (0.06, 0.08, 0.35), RUEDA)                    # horquilla
    m.caja((0.7, 0, 0.88), (0.04, 0.16, 0.1), FARO)
    m.caja((-0.75, 0, 0.75), (0.25, 0.32, 0.1), RUEDA)                    # parrilla trasera
    return m


# ------------------------------------------------------------------ animación
def objeto_xml(oid, modelo, keys, z_extra=0.0, shape="box", rot_lineal=False, extra=""):
    """keys: [(t_seg, x, y, z, heading_rad)]. Interpola lineal; giro instantáneo.
    extra: atributos adicionales (p. ej. explode="Y": el kart da un vuelco en vez de ser arrastrado)."""
    x0, y0, z0, h0 = keys[0][1], keys[0][2], keys[0][3], keys[0][4]
    out = ['  <object id="%s" type="animation" xyz="%.2f %.2f %.2f" hpr="0.0 %.1f 0.0" scale="1.00 1.00 1.00" '
           'interaction="static" shape="%s" model="%s" skeletal-animation="false"%s>\n'
           % (oid, x0, z0 + z_extra, y0, -math.degrees(h0), shape, modelo, (" " + extra) if extra else "")]
    if len(keys) > 1:
        canales = (("LocX", 1, 1.0, "linear"), ("LocZ", 2, 1.0, "linear"),
                   ("LocY", 3, 1.0, "linear"), ("RotY", 4, -57.29578, "linear" if rot_lineal else "const"))
        for nombre, idx, fac, interp in canales:
            out.append('    <curve channel="%s" interpolation="%s" extend="cyclic">\n' % (nombre, interp))
            for k in keys:
                val = k[idx] * fac + (z_extra if nombre == "LocY" else 0.0)
                out.append('      <p c="%.3f %.3f"/>\n' % (1 + k[0] * FPS, val))
            out.append('    </curve>\n')
    out.append('  </object>\n')
    return "".join(out)


def ida_y_vuelta(a, b, za, zb, vel, espera_a, espera_b):
    """Va de a a b, espera, vuelve, espera. Devuelve keys cíclicas."""
    d = (b - a); L = d.length
    h_ida = math.atan2(d.y, d.x); h_vuelta = h_ida + math.pi
    t, keys = 0.0, []
    keys.append((t, a.x, a.y, za, h_ida))
    t += espera_a; keys.append((t, a.x, a.y, za, h_ida))
    t += L / vel; keys.append((t, b.x, b.y, zb, h_ida))
    keys.append((t + 0.01, b.x, b.y, zb, h_vuelta))
    t += espera_b; keys.append((t, b.x, b.y, zb, h_vuelta))
    t += L / vel; keys.append((t, a.x, a.y, za, h_vuelta))
    keys.append((t + 0.01, a.x, a.y, za, h_ida))
    return keys


def por_el_suelo(keys, z_suelo, paso=1.5):
    """Agrega puntos intermedios cada `paso` metros a la altura real del suelo: si solo se
    interpola entre los extremos, en calles con pendiente el vehículo cruza hundido."""
    out = []
    for k0, k1 in zip(keys, keys[1:]):
        t0, x0, y0, _, h0 = k0
        t1, x1, y1, _, _ = k1
        L = math.hypot(x1 - x0, y1 - y0)
        pasos = max(1, int(L / paso))
        for s in range(pasos):
            f = s / pasos
            x, y = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
            out.append((t0 + (t1 - t0) * f, x, y, z_suelo(Vector((x, y))) + 0.02, h0))
    t, x, y, _, h = keys[-1]
    out.append((t, x, y, z_suelo(Vector((x, y))) + 0.02, h))
    return out


# ------------------------------------------------------------------ generación
def generar(c):
    """c: dict con M, n, trans, raudales, lomadas, tr_z, dist_idx, carpeta, mats, VEREDA, CORDON, PASO.
    Devuelve (xml_objetos, zonas_colectivo, resumen)."""
    M, n, PASO = c["M"], c["n"], c["PASO"]
    VEREDA, CORDON = c["VEREDA"], c["CORDON"]
    dist_idx, tr_z, mats, carpeta = c["dist_idx"], c["tr_z"], c["mats"], c["carpeta"]
    trans, raudales, lomadas = c["trans"], c["raudales"], c["lomadas"]
    xml, ocupados = [], []
    resumen = {}

    def libre(i, radio_m):
        r = radio_m / PASO
        if dist_idx(i, 0) < 45 / PASO:
            return False
        if any(dist_idx(i, tr["ci"]) < (tr["w"] / 2 + 6) / PASO + r for tr in trans):
            return False
        if any(dist_idx(i, rr["ci"]) < (rr["w"] / 2 + 12) / PASO + r for rr in raudales):
            return False
        if any(dist_idx(i, j) < 8 / PASO + r for j in lomadas):
            return False
        return all(dist_idx(i, j) > r + rj for j, rj in ocupados)

    def recta(i, largo_m):
        k = int(largo_m / PASO)
        return M[(i - k) % n]["t"].angle(M[(i + k) % n]["t"]) < math.radians(4)

    # --- modelos (se exportan una vez y se reutilizan)
    modelos = {
        "perro": [perro(col).exportar("gtasu_perro_%d" % k, carpeta, mats) for k, col in enumerate((0, 1, 2, 3))],
        "peaton": [peaton(random.choice(ROPA), random.choice(ROPA[1:4] + [27]), random.choice(PIEL),
                          random.choice(PELO)).exportar("gtasu_peaton_%d" % k, carpeta, mats) for k in range(5)],
        "moto": [moto(random.choice(AUTO), random.choice(ROPA), random.choice(AUTO)).exportar(
                 "gtasu_moto_%d" % k, carpeta, mats) for k in range(3)],
        "auto": [auto(col).exportar("gtasu_auto_%d" % k, carpeta, mats) for k, col in enumerate((24, 25, 26, 30))],
        "motocarro": [motocarro(col, random.choice(ROPA), random.choice(AUTO), carga, toldo).exportar(
                      "gtasu_motocarro_%d" % k, carpeta, mats)
                      for k, (col, carga, toldo) in enumerate(((25, "cajas", 9), (24, "garrafas", None), (30, "bananas", 13)))],
        "colectivo": [colectivo("gtasu_colectivo_%d.png" % k).exportar("gtasu_colectivo_%d" % k, carpeta, mats)
                      for k in range(2)],
        "camion": [camion(cab, car).exportar("gtasu_camion_%d" % k, carpeta, mats)
                   for k, (cab, car) in enumerate(((26, 28), (24, 26), (25, 31)))],
    }
    modelos["auto"] += [auto(col).exportar("gtasu_auto_%d" % (4 + k), carpeta, mats)
                        for k, col in enumerate((27, 28, 31, 29))]
    modelos["auto_volt"] = [auto(col, volt=True).exportar("gtasu_auto_volt_%d" % k, carpeta, mats)
                            for k, col in enumerate((26, 28, 27, 25))]

    # --- colectivos viejos parados en la mano (estáticos, ocupan medio carril)
    zonas_colectivo = []
    for k in range(2):
        for _ in range(300):
            i = random.randrange(n)
            if libre(i, 14) and recta(i, 10):
                break
        else:
            continue
        m = M[i]
        lado = -1 if k == 0 else 1
        lat = lado * (m["w"] / 2 - 1.25 - 0.25)
        p = m["p"] + m["nrm"] * lat
        h = math.atan2(m["t"].y, m["t"].x) + (0 if lado == -1 else math.pi)
        xml.append(objeto_xml("colectivo_%d" % k, modelos["colectivo"][k], [(0, p.x, p.y, m["z"], h)]))
        ocupados.append((i, 8 / PASO))
        zonas_colectivo.append((i, int(9 / PASO), lado, abs(lat) - 1.25 - 1.2))
    resumen["colectivos"] = len(zonas_colectivo)

    # --- autos y camiones estacionados contra el cordón (ocupan parte del carril)
    estacionados = camiones = 0
    s_pos = random.uniform(20, 40)
    total_m = n * PASO
    while s_pos < total_m - 20:
        i = int(s_pos / PASO) % n
        es_camion = random.random() < 0.12
        largo = 7.6 if es_camion else 4.2
        ancho = 2.4 if es_camion else 1.8
        if libre(i, largo / 2 + 1.5) and recta(i, largo / 2 + 2):
            m = M[i]
            lado = random.choice((-1, 1))
            lat = lado * (m["w"] / 2 - ancho / 2 - 0.2)
            p = m["p"] + m["nrm"] * lat + m["t"] * random.uniform(-0.5, 0.5)
            h = math.atan2(m["t"].y, m["t"].x) + (0 if lado == -1 else math.pi) + random.uniform(-0.06, 0.06)
            if es_camion:
                mod = random.choice(modelos["camion"])
            else:
                mod = random.choice(modelos["auto_volt"] if random.random() < 0.35 else modelos["auto"])
            # objeto con masa: el colectivo los empuja; un auto chico apenas los mueve
            xml.append('  <object type="movable" id="estacionado_%d" xyz="%.2f %.2f %.2f" hpr="0.0 %.1f 0.0" '
                       'scale="1.00 1.00 1.00" shape="box" mass="%.0f" linear-damping="0.35" angular-damping="0.6" '
                       'friction="0.9" model="%s" skeletal-animation="false"/>\n'
                       % (estacionados + camiones, p.x, m["z"] + 0.05, p.y, -math.degrees(h),
                          MASA_CAMION if es_camion else MASA_AUTO, mod))
            ocupados.append((i, (largo / 2 + 0.5) / PASO))
            zonas_colectivo.append((i, int((largo / 2 + 1) / PASO), lado, abs(lat) - ancho / 2 - 1.2))
            if es_camion:
                camiones += 1
            else:
                estacionados += 1
            s_pos += random.uniform(25, 55)
        else:
            s_pos += 6
    resumen["autos_estacionados"] = estacionados
    resumen["camiones_estacionados"] = camiones

    # --- autos y motos que cruzan en las esquinas sin frenar
    por_esquina = {}
    for tr in trans:
        por_esquina.setdefault(tr["ci"], []).append(tr)
    cruces = 0

    def fuera_de_pista(pt, margen=3.0):
        """El punto de espera no puede caer sobre otro tramo de nuestra calle
        (pasa con transversales cortas que vuelven a la pista): trabaría a todos."""
        return all((pt - mm["p"]).length > mm["w"] / 2 + margen for mm in M)

    esquinas = list(por_esquina.items())
    random.shuffle(esquinas)
    for ci, lst in esquinas:
        if dist_idx(ci, 0) < 45 / PASO or any(dist_idx(ci, rr["ci"]) < 20 / PASO for rr in raudales):
            continue
        par = [(a, b) for a in lst for b in lst if a is not b and a["f"].dot(b["f"]) < -0.6]
        es_moto = random.random() < 0.45
        if es_moto:  # a veces es un motocarro
            modelo = random.choice(modelos["motocarro"] if random.random() < 0.4 else modelos["moto"])
        else:
            modelo = random.choice(modelos["auto"] + modelos["auto_volt"])
        vel = random.uniform(10, 13) if es_moto else random.uniform(7, 10)
        if par:   # cruce completo: atraviesa de una transversal a la otra
            ta, tb = par[0]
            da, db = min(16.0, ta["L"] - 2), min(16.0, tb["L"] - 2)
            a, b = ta["c"] + ta["f"] * da, tb["c"] + tb["f"] * db
            if not (fuera_de_pista(a) and fuera_de_pista(b)):
                continue
            keys = ida_y_vuelta(a, b, tr_z(ta, da), tr_z(tb, db), vel,
                                random.uniform(4, 12), random.uniform(4, 12))
        else:     # T: se asoma a nuestra calle sin mirar y vuelve atrás
            ta = lst[0]
            d0 = min(14.0, ta["L"] - 2)
            a = ta["c"] + ta["f"] * d0
            if not fuera_de_pista(a):
                continue
            b = ta["c"] + ta["f"] * (ta["s0"] - 3.0)  # 3 m dentro de nuestra calzada
            keys = ida_y_vuelta(a, b, tr_z(ta, d0), M[ci]["z"], vel * 0.6,
                                random.uniform(5, 12), random.uniform(1.0, 2.5))
            # vuelve marcha atrás: sin girar
            keys = [(t, x, y, z, keys[0][4]) for t, x, y, z, _ in keys]
        if "z_suelo" in c:
            keys = por_el_suelo(keys, c["z_suelo"])
        xml.append(objeto_xml("cruce_%d" % cruces, modelo, keys))
        cruces += 1
        if cruces >= 6:
            break
    resumen["vehiculos_cruzando"] = cruces

    # --- perros callejeros que se tiran a la calle
    perros = 0
    for k in range(2):
        for _ in range(300):
            i = random.randrange(n)
            if libre(i, 6):
                break
        else:
            continue
        m = M[i]
        a = m["p"] + m["nrm"] * (m["w"] / 2 + 1.6)
        b = m["p"] - m["nrm"] * (m["w"] / 2 + 1.6)
        if random.random() < 0.5:
            a, b = b, a
        b = b + m["t"] * random.uniform(-4, 4)  # cruza en diagonal
        keys = ida_y_vuelta(a, b, m["z"] + CORDON * 0.5, m["z"] + CORDON * 0.5, random.uniform(3.5, 5.5),
                            random.uniform(2, 9), random.uniform(2, 9))
        xml.append(objeto_xml("perro_%d" % k, random.choice(modelos["perro"]), keys, extra=ATROPELLABLE))
        ocupados.append((i, 5 / PASO))
        perros += 1
    resumen["perros"] = perros

    # --- peatones que cruzan por la esquina (sin senda peatonal, claro)
    peatones = 0
    for tr in trans:
        if peatones >= 7:
            break
        if random.random() < 0.45:
            continue
        i = (tr["ci"] - tr["lado"] * 0 - int((tr["w"] / 2 + 2.0) / PASO)) % n
        if dist_idx(i, 0) < 45 / PASO:
            continue
        m = M[i]
        a = m["p"] + m["nrm"] * (m["w"] / 2 + 1.2)
        b = m["p"] - m["nrm"] * (m["w"] / 2 + 1.2)
        if random.random() < 0.5:
            a, b = b, a
        keys = ida_y_vuelta(a, b, m["z"] + CORDON * 0.5, m["z"] + CORDON * 0.5, random.uniform(1.1, 1.6),
                            random.uniform(3, 10), random.uniform(3, 10))
        xml.append(objeto_xml("peaton_%d" % peatones, random.choice(modelos["peaton"]), keys, extra=ATROPELLABLE))
        peatones += 1
    resumen["peatones"] = peatones

    # --- motos zigzagueando a contramano por una recta
    motos = 0
    for k in range(2):
        for _ in range(400):
            i = random.randrange(n)
            if libre(i, 40) and recta(i, 35):
                break
        else:
            continue
        pasos = 8
        largo = 60.0
        keys, t = [], 0.0
        vel = random.uniform(9, 12)
        puntos = []
        for s in range(pasos + 1):
            j = (i + int((-largo / 2 + largo * s / pasos) / PASO)) % n
            mm = M[j]
            lat = (1.8 if s % 2 else -1.8) * random.uniform(0.6, 1.0)
            puntos.append((mm["p"] + mm["nrm"] * lat, mm["z"]))
        ruta = puntos + puntos[-2::-1]  # ida y vuelta
        for s, (p, z) in enumerate(ruta):
            if s:
                q, _ = ruta[s - 1]
                t += (p - q).length / vel
            sig = ruta[min(s + 1, len(ruta) - 1)][0]
            d = sig - p if s < len(ruta) - 1 else p - ruta[s - 1][0]
            keys.append((t, p.x, p.y, z, math.atan2(d.y, d.x)))
        keys.append((t + 1.5, keys[-1][1], keys[-1][2], keys[-1][3], keys[0][4]))  # pausa y repite
        xml.append(objeto_xml("moto_zigzag_%d" % k, random.choice(modelos["moto"]), keys, extra=MOTO_CHOQUE))
        ocupados.append((i, 32 / PASO))
        motos += 1
    resumen["motos_zigzag"] = motos

    # --- enjambre de motos: dan la vuelta entera, algunas a contramano
    enjambre = 0
    for k in range(12):
        contramano = k % 4 == 3
        vel = random.uniform(9, 15)
        carril = random.uniform(-1, 1)
        fase = random.uniform(0, 2 * math.pi)
        idxs = list(range(0, n, int(8 / PASO)))
        if contramano:
            idxs = idxs[::-1]
        desfase = random.randrange(len(idxs))
        idxs = idxs[desfase:] + idxs[:desfase]
        keys, t, h_prev = [], 0.0, None
        pts = []
        for j, i in enumerate(idxs):
            m = M[i]
            margen = m["w"] / 2 - 2.9  # lejos de los estacionados
            lat = max(-margen, min(margen, margen * (0.6 * carril + 0.4 * math.sin(fase + j * 0.35))))
            pts.append((m["p"] + m["nrm"] * lat, m["z"]))
        pts.append(pts[0])
        for j, (p, z) in enumerate(pts):
            if j:
                t += (p - pts[j - 1][0]).length / vel
            d = (pts[min(j + 1, len(pts) - 1)][0] - p) if j < len(pts) - 1 else (p - pts[j - 1][0])
            h = math.atan2(d.y, d.x)
            if h_prev is not None:  # sin saltos de 360 grados al girar
                while h - h_prev > math.pi:
                    h -= 2 * math.pi
                while h - h_prev < -math.pi:
                    h += 2 * math.pi
            h_prev = h
            keys.append((t, p.x, p.y, z, h))
        mod = random.choice(modelos["motocarro"] if random.random() < 0.4 else modelos["moto"])  # 4 de cada 10: motocarro
        xml.append(objeto_xml("moto_%d" % k, mod, keys, rot_lineal=True, extra=MOTO_CHOQUE))
        enjambre += 1
    resumen["motos_circulando"] = enjambre

    # --- v1.2: cosas en las veredas (ronda de tereré, sombrilla de yuyos, cajones, basura, paradas,
    # motos estacionadas). Azar propio para no cambiar el resto de la pista.
    rv = random.Random(4242 + n)
    vereda = {
        "terere": [ronda_terere(s_, c_).exportar("gtasu_terere_%d" % k, carpeta, mats)
                   for k, (s_, c_) in enumerate(((10, 9), (8, 9), (10, 8)))],
        "sombrilla": [sombrilla(col).exportar("gtasu_sombrilla_%d" % k, carpeta, mats) for k, col in enumerate((8, 12, 9))],
        "cajones": [cajones_cerveza(col).exportar("gtasu_cajones_%d" % k, carpeta, mats) for k, col in enumerate((8, 12))],
        "basura": [bolsas_basura().exportar("gtasu_basura", carpeta, mats)],
        "parada": [parada().exportar("gtasu_parada", carpeta, mats)],
        "moto": [moto_estacionada(col).exportar("gtasu_moto_estacionada_%d" % k, carpeta, mats)
                 for k, col in enumerate((24, 27, 25))],
    }
    obst = c.get("obstaculos", [])
    en_tr = c.get("en_transversal")
    puestos = []
    cosas = 0
    for lado in (1, -1):
        s_m = rv.uniform(5, 20)
        while s_m < total_m - 5:
            i = int(s_m / PASO) % n
            m = M[i]
            tipo = rv.choice(["terere", "terere", "sombrilla", "cajones", "basura", "basura", "parada", "moto", "moto"])
            fondo = 0.9 if tipo == "parada" else VEREDA - 1.1          # la parada va junto al cordón
            p = m["p"] + lado * m["nrm"] * (m["w"] / 2 + fondo)
            if (dist_idx(i, 0) > 25 / PASO and not (en_tr and en_tr(p, margen=VEREDA + 2))
                    and all((p - q).length > 2.2 for q in obst + puestos)):
                h = math.atan2(m["t"].y, m["t"].x) + (math.pi / 2 if tipo == "moto" else 0) + rv.uniform(-0.3, 0.3)
                if tipo == "parada":
                    h = math.atan2(-lado * m["nrm"].y, -lado * m["nrm"].x)  # el banco mira a la calle
                xml.append(objeto_xml("vereda_%d" % cosas, rv.choice(vereda[tipo]), [(0, p.x, p.y, m["z"] + CORDON, h)]))
                puestos.append(p)
                cosas += 1
            s_m += rv.uniform(14, 34)
    resumen["cosas_en_veredas"] = cosas
    return xml, zonas_colectivo, resumen
