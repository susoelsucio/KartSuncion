"""
KartSuncion - Genera una pista de SuperTuxKart en Blender a partir de una vuelta OSM.

Uso (sin abrir la interfaz de Blender):
  blender -b -noaudio --python blender_pista.py -- VUELTA.json --code asu_villamorra --name "Villa Morra" \
      --assets RUTA/stk-assets --blend RUTA/salida.blend

Antes hay que generar las texturas propias en stk-assets/tracks/CODE con
texturas_gtasu.py (lo hace 03_generar_pista.sh).

Crea: calzada (asfalto/empedrado según OSM) con baches y lomadas, calles
transversales en cada esquina, cordón y veredas, terreno, casas con fachadas,
árboles, carteles con el nombre de las calles, raudales que cruzan en las
esquinas en bajada, driveline, línea de control, ítems, sol y cielo.
Guarda el .blend y exporta la pista a stk-assets/tracks/CODE.
"""
import argparse, json, math, os, random, re, sys, unicodedata
import bpy, bmesh
from mathutils import Vector, kdtree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import caos_urbano

# ---------------------------------------------------------------- parámetros
ANCHO_VIA = {"trunk": 16.0, "trunk_link": 11.0, "primary": 16.0, "secondary": 14.0, "tertiary": 12.0, "residential": 10.0}
ANCHO_DEFECTO = 10.0
VEREDA = 3.5           # ancho de vereda (m)
CORDON = 0.15          # altura del cordón (m)
RADIO_ESQUINA = 16.0   # radio de redondeo de esquinas (m)
PASO = 1.0             # separación entre muestras de la calle (m)
LOMADA_ALTO = 0.28     # altura de las lomadas (m)
LOMADA_MEDIO_LARGO = 1.6  # media longitud de la lomada (m): más corta = más brusca
EMPEDRADO_RUGOSIDAD = 0.06  # irregularidad de las piedras (m): hace temblar el kart
COLUMNAS = 10          # subdivisiones a lo ancho de la calzada (para baches y lomadas)
TERRENO_MAX = 60.0     # distancia máxima de terreno a cada lado (m)
CELDA = 1.5            # tamaño de celda del terreno (m)
PENDIENTE_MAX = 0.07     # pendiente máxima de la calle principal
TRANSVERSAL_LARGO = 25.0  # largo visible de cada calle transversal (m)
RAUDAL_INCLINACION = 0.7  # grados de inclinación del agua sobre la calzada (define hacia dónde empuja)
RAUDAL_VELOCIDAD = 0.8    # velocidad de la textura del agua (repeticiones de 4 m por segundo)
PLANTA_BAJA = 3.2      # altura de planta baja (m)
PISO = 3.0             # altura de cada piso superior (m)
FACHADA_ANCHO = 12.0   # metros que cubre una textura de fachada
N_COLORES = 8          # variantes de color de fachada (texturas_gtasu.py)
N_NEGOCIOS = 16        # carteles de negocios (texturas_gtasu.py)
PROB_NEGOCIO = 0.4     # fracción de edificios con cartel de negocio

TEX = {
    "asfalto": "city_asphalt_1.jpg",
    "empedrado": "stktex_generic_cobbleStoneA.png",
    "vereda": "city_concrete.png",
    "terreno": "grass2.jpg",
}
EMPEDRADOS = {"cobblestone", "unhewn_cobblestone", "sett", "paving_stones"}
ARBOLES = [("stklib_jungleTree_b", 1.1, 1.6), ("stklib_jungleTree_b", 1.1, 1.6),
           ("hd_palmTree_a", 0.9, 1.2), ("stklib_jungleTree_a", 0.26, 0.34)]


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("vuelta")
    ap.add_argument("--code", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--assets", required=True)
    ap.add_argument("--blend", required=True)
    ap.add_argument("--vueltas", type=int, default=3)
    ap.add_argument("--semilla", type=int, default=595)
    ap.add_argument("--raudales", type=int, default=2, help="cantidad de raudales (0 = ninguno)")
    ap.add_argument("--raudal-fuerza", type=float, default=15.0,
                    help="empuje lateral en m/s2 para karts pesados (livianos: x2.8)")
    ap.add_argument("--zonas-baches", type=int, default=20)
    ap.add_argument("--lomadas", type=int, default=9)
    ap.add_argument("--rio", default=None,
                    help="calle costera (parte del nombre): del lado de afuera de la vuelta hay agua")
    ap.add_argument("--noche", action="store_true",
                    help="versión nocturna: luna, faroles con luz real, carteles encendidos, faros, sin tormenta")
    ap.add_argument("--rio-dir", default="0,1", help="dirección x,y hacia donde está el agua (0,1 = norte)")
    return ap.parse_args(argv)


def slug(nombre):
    s = unicodedata.normalize("NFKD", nombre).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


# ---------------------------------------------------------------- geometría 2D
def simplificar(pts, eps=2.5):
    """Douglas-Peucker sobre el lazo cerrado: quita puntos que casi no cambian la forma,
    para que las esquinas se puedan redondear con un radio amplio."""
    def rdp(seg):
        if len(seg) < 3:
            return seg
        a, b = Vector((seg[0]["x"], seg[0]["y"])), Vector((seg[-1]["x"], seg[-1]["y"]))
        ab = b - a
        L = ab.length or 1e-6
        mejor, idx = 0.0, 0
        for k in range(1, len(seg) - 1):
            p = Vector((seg[k]["x"], seg[k]["y"]))
            d = abs(ab.x * (p.y - a.y) - ab.y * (p.x - a.x)) / L
            if d > mejor:
                mejor, idx = d, k
        if mejor <= eps:
            return [seg[0], seg[-1]]
        return rdp(seg[:idx + 1])[:-1] + rdp(seg[idx:])
    # partir el lazo en el punto más lejano al primero
    p0 = Vector((pts[0]["x"], pts[0]["y"]))
    k = max(range(len(pts)), key=lambda i: (Vector((pts[i]["x"], pts[i]["y"])) - p0).length)
    a = rdp(pts[:k + 1])
    b = rdp(pts[k:] + [pts[0]])
    out = a[:-1] + b[:-1]
    return out if len(out) >= 4 else pts


def quitar_quiebres(pts, largo_max=25.0):
    """Quiebres en S (la calle se corre unos metros en un cruce, típico de OSM): dos esquinas
    opuestas separadas por un tramo corto. Se reemplazan por un solo punto intermedio, así la
    pista sigue en diagonal suave en vez de doblar dos veces casi en ángulo recto (la IA se
    trababa ahí)."""
    cambio = True
    while cambio and len(pts) > 5:
        cambio = False
        n = len(pts)
        for i in range(n):
            a, b, c, d = (Vector((pts[(i + k) % n]["x"], pts[(i + k) % n]["y"])) for k in (-1, 0, 1, 2))
            d1, d2, d3 = b - a, c - b, d - c
            if min(d1.length, d2.length, d3.length) < 0.01 or d2.length > largo_max:
                continue
            g1 = d1.to_2d().angle_signed(d2.to_2d()); g2 = d2.to_2d().angle_signed(d3.to_2d())
            if g1 * g2 < 0 and abs(g1) > math.radians(30) and abs(g2) > math.radians(30):
                pb, pc = pts[i], pts[(i + 1) % n]
                medio = dict(pb, x=(pb["x"] + pc["x"]) / 2, y=(pb["y"] + pc["y"]) / 2, z=(pb["z"] + pc["z"]) / 2)
                j = (i + 1) % n
                pts = [medio if k == i else q for k, q in enumerate(pts) if k != j]
                cambio = True
                break
    return pts


def redondear_esquinas(pts):
    """Sustituye cada esquina por una curva (Bézier cuadrática ~ arco)."""
    n, out = len(pts), []
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        a, b, c = Vector((p0["x"], p0["y"])), Vector((p1["x"], p1["y"])), Vector((p2["x"], p2["y"]))
        d1, d2 = (b - a), (c - b)
        if d1.length < 0.01 or d2.length < 0.01:
            continue
        ang = d1.angle(d2)
        if ang < math.radians(4):
            out.append((b, p1["z"], pts[i - 1]))
            continue
        t = min(RADIO_ESQUINA * math.tan(ang / 2), 0.45 * d1.length, 0.45 * d2.length)
        A, B = b - d1.normalized() * t, b + d2.normalized() * t
        k = max(4, int(math.degrees(ang) / 8))
        for j in range(k + 1):
            u = j / k
            q = (1 - u) ** 2 * A + 2 * (1 - u) * u * b + u ** 2 * B
            out.append((q, p1["z"], pts[i - 1] if u < 0.5 else p1))
    return out  # (pos2d, z, atributo_del_tramo_entrante)


def remuestrear(poli):
    """Muestras equiespaciadas a lo largo del lazo cerrado."""
    segs, total = [], 0.0
    for i in range(len(poli)):
        a, b = poli[i], poli[(i + 1) % len(poli)]
        L = (b[0] - a[0]).length
        if L > 1e-6:
            segs.append((total, L, a, b)); total += L
    n = max(16, int(total / PASO))
    paso = total / n
    out, k = [], 0
    for i in range(n):
        s = i * paso
        while k < len(segs) - 1 and segs[k][0] + segs[k][1] < s:
            k += 1
        s0, L, a, b = segs[k]
        u = (s - s0) / L
        out.append({"p": a[0].lerp(b[0], u), "z": a[1] + (b[1] - a[1]) * u, "attr": b[2]})
    return out, total


def suavizar(vals, ventana):
    n, r = len(vals), max(1, int(ventana))
    pref = [0.0]
    ext = vals[-r:] + vals + vals[:r]
    for v in ext:
        pref.append(pref[-1] + v)
    return [(pref[i + 2 * r + 1] - pref[i]) / (2 * r + 1) for i in range(n)]


# ---------------------------------------------------------------- materiales
class Materiales:
    def __init__(self, assets, carpeta):
        self.assets, self.carpeta, self.cache = assets, carpeta, {}

    def __call__(self, archivo):
        if archivo in self.cache:
            return self.cache[archivo]
        ruta = os.path.join(self.carpeta, archivo)
        if not os.path.exists(ruta):
            ruta = None
            for raiz, _, archivos in os.walk(os.path.join(self.assets, "textures")):
                if archivo in archivos:
                    ruta = os.path.join(raiz, archivo); break
        if ruta is None:
            raise SystemExit("Falta la textura " + archivo)
        m = bpy.data.materials.new(os.path.splitext(archivo)[0])
        m.use_nodes = True
        nt = m.node_tree
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(ruta, check_existing=True)
        nt.links.new(tex.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"])
        self.cache[archivo] = m
        return m


class Malla:
    """bmesh con lista de materiales por nombre de textura."""
    def __init__(self, mats):
        self.bm = bmesh.new()
        self.uv = self.bm.loops.layers.uv.new()
        self.mats, self.idx = mats, {}

    def cara(self, verts, textura, uvs):
        f = self.bm.faces.new(verts)
        if textura not in self.idx:
            self.idx[textura] = len(self.idx)
        f.material_index = self.idx[textura]
        for lp, c in zip(f.loops, uvs):
            lp[self.uv].uv = c
        return f

    def v(self, co):
        return self.bm.verts.new(co)

    def objeto(self, nombre, normales=False):
        if normales:
            bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
        me = bpy.data.meshes.new(nombre)
        self.bm.to_mesh(me); self.bm.free()
        for t, _ in sorted(self.idx.items(), key=lambda x: x[1]):
            me.materials.append(self.mats(t))
        ob = bpy.data.objects.new(nombre, me)
        bpy.context.scene.collection.objects.link(ob)
        return ob


def uv_calzada(tex, s, lat_frac, w):
    """Asfalto: la textura (2:1, líneas a lo largo de U) cubre todo el ancho.
    Empedrado y otros: mosaico de 3 m."""
    if tex == TEX["asfalto"]:
        return (s / (2.0 * w), lat_frac)
    return (s / 3.0, lat_frac * w / 3.0)


def dentro(q, cuad):
    """¿Punto q dentro del cuadrilátero convexo cuad (en cualquier sentido)?"""
    sig = None
    for k in range(4):
        a, b = cuad[k], cuad[(k + 1) % 4]
        c = (b.x - a.x) * (q.y - a.y) - (b.y - a.y) * (q.x - a.x)
        if abs(c) < 1e-9:
            continue
        if sig is None:
            sig = c > 0
        elif (c > 0) != sig:
            return False
    return True


def v3(p2, z):
    return Vector((p2.x, p2.y, z))


# ---------------------------------------------------------------- construcción
def construir(a):
    random.seed(a.semilla)
    for ob in list(bpy.data.objects):  # escena vacía
        bpy.data.objects.remove(ob, do_unlink=True)
    datos = json.load(open(a.vuelta, encoding="utf-8"))
    pts = datos["puntos"]
    cx = sum(p["x"] for p in pts) / len(pts); cy = sum(p["y"] for p in pts) / len(pts)
    pts = [dict(p, x=p["x"] - cx, y=p["y"] - cy) for p in pts]  # centrar en el origen

    n_osm = len(pts)
    pts_orig = pts  # las transversales usan los índices originales
    pts = simplificar(pts)
    print("TRAZADO: %d puntos OSM -> %d tras simplificar" % (n_osm, len(pts)))
    n_antes = len(pts)
    pts = quitar_quiebres(pts)
    if len(pts) < n_antes:
        print("TRAZADO: %d quiebres en S enderezados" % (n_antes - len(pts)))
    poli = redondear_esquinas(pts)
    M, total = remuestrear(poli)
    n = len(M)

    zs = suavizar(suavizar([m["z"] for m in M], 40.0 / PASO), 25.0 / PASO)
    # límite de pendiente: los datos de altura (DEM de 90 m, en metros enteros) traen saltos
    # irreales; una calle de Asunción empinada ronda el 7 %
    lim = PENDIENTE_MAX * PASO
    for _ in range(400):
        cambio = False
        for i in range(n):
            j = (i + 1) % n
            d = zs[j] - zs[i]
            if abs(d) > lim:
                exceso = (abs(d) - lim) / 2 * (1 if d > 0 else -1)
                zs[i] += exceso; zs[j] -= exceso
                cambio = True
        if not cambio:
            break
    ws = suavizar([ANCHO_VIA.get(m["attr"]["via"], ANCHO_DEFECTO) for m in M], 8.0 / PASO)
    for m, z, w in zip(M, zs, ws):
        m["z"], m["w"] = z, w
        m["emp"] = m["attr"]["pavimento"] in EMPEDRADOS

    # salida en el 65 % de la recta más larga
    tang = [(M[(i + 1) % n]["p"] - M[i - 1]["p"]).normalized() for i in range(n)]
    rectas, ini = [], 0
    for i in range(1, n + 1):
        if tang[i % n].angle(tang[(i - 1) % n]) > math.radians(1.5) or i == n:
            rectas.append((i - ini, ini)); ini = i
    largo, ini = max(rectas)
    inicio = (ini + int(largo * 0.65)) % n
    M = M[inicio:] + M[:inicio]
    tang = tang[inicio:] + tang[:inicio]
    s = 0.0
    for i, (m, t) in enumerate(zip(M, tang)):
        m["t"], m["nrm"], m["s"] = t, Vector((-t.y, t.x)), s  # nrm = izquierda (interior)
        s += (M[(i + 1) % n]["p"] - m["p"]).length

    kd = kdtree.KDTree(n)
    for i, m in enumerate(M):
        kd.insert(v3(m["p"], 0), i)
    kd.balance()

    def cerca(p2):
        _, i, d = kd.find((p2.x, p2.y, 0))
        return i, d

    def sobre_calzada(p2, margen=1.2):
        """¿Cae sobre la calzada de algún tramo de la pista? (en loops que pasan cerca de sí
        mismos, la vereda de un tramo puede quedar encima de la calle de otro)."""
        for _, i, d in kd.find_range((p2.x, p2.y, 0), 40.0):
            if d < M[i]["w"] / 2 + margen:
                return True
        return False

    def dist_idx(i, j):
        d = abs(i - j)
        return min(d, n - d)

    rio_dir = Vector(tuple(float(x) for x in a.rio_dir.split(","))).normalized()

    def es_rio(p2):
        """Del lado de afuera (derecha) de la calle costera: agua."""
        if not a.rio:
            return False
        i, _ = cerca(p2)
        m = M[i]
        afuera = -m["nrm"]  # la derecha de un lazo antihorario es el exterior
        return (a.rio.lower() in m["attr"]["calle"].lower() and afuera.dot(rio_dir) > 0.3 and
                (p2 - m["p"]).dot(m["nrm"]) < -(m["w"] / 2 + VEREDA + 0.5))

    carpeta = os.path.join(a.assets, "tracks", a.code)
    mats = Materiales(a.assets, carpeta)

    # ---- calles transversales
    trans = []
    for c in datos.get("cruces", []):
        p0 = pts_orig[c["i"]]
        ci, _ = cerca(Vector((p0["x"], p0["y"])))
        f = Vector((c["dx"], c["dy"])).normalized()
        m = M[ci]
        lado = 1 if f.dot(m["nrm"]) > 0 else -1
        if abs(f.dot(m["nrm"])) < 0.35:
            continue  # casi paralela a nuestra calle: es la continuación, no un cruce
        wc = ANCHO_VIA.get(c["via"], ANCHO_DEFECTO) - 1.0
        L = min(TRANSVERSAL_LARGO, c["largo"])
        dz = max(-0.08 * L, min(0.08 * L, c["z_fin"] - p0["z"]))
        trans.append({"ci": ci, "f": f, "perp": Vector((-f.y, f.x)), "lado": lado, "w": wc, "L": L,
                      "z0": m["z"], "dz": dz, "calle": c["calle"], "via": c["via"],
                      "emp": c["pavimento"] in EMPEDRADOS, "c": m["p"].copy(),
                      "s0": m["w"] / 2 / abs(f.dot(m["nrm"]))})  # distancia del centro al cordón

    def tr_z(tr, al, p2=None):
        """Altura de la transversal a una distancia al del cruce. Si se da el punto p2, la
        boca arranca a la altura real de la calle principal en ese costado (sin escalones
        en calles con pendiente)."""
        u = min(1.0, max(0.0, (al - tr["s0"]) / max(1.0, tr["L"] - tr["s0"])))
        base = tr["z0"]
        if p2 is not None:
            o = (p2 - tr["c"]).dot(tr["perp"])
            borde = tr["c"] + tr["perp"] * o + tr["f"] * tr["s0"]
            _, ib, _ = kd.find((borde.x, borde.y, 0))
            base = M[ib]["z"]
        return base + tr["dz"] * u

    def en_transversal(p2, margen=0.0, extra_largo=0.0):
        for tr in trans:
            d = p2 - tr["c"]
            al, pe = d.dot(tr["f"]), abs(d.dot(tr["perp"]))
            if -1.0 < al < tr["L"] + extra_largo and pe < tr["w"] / 2 + margen:
                return tr
        return None

    def z_suelo(p2):
        """Altura del suelo (calzada, vereda o transversal) en un punto."""
        i, _ = cerca(p2)
        m = M[i]
        lat = abs((p2 - m["p"]).dot(m["nrm"]))
        if lat <= m["w"] / 2:
            return m["z"]
        tr = en_transversal(p2, margen=VEREDA)
        if tr:
            al = (p2 - tr["c"]).dot(tr["f"])
            return tr_z(tr, al, p2)
        return m["z"] + CORDON

    # ---- raudales: esquinas donde una transversal baja con fuerza
    por_esquina = {}
    for tr in trans:
        por_esquina.setdefault(tr["ci"], []).append(tr)
    candidatos = []
    for ci, lst in por_esquina.items():
        mejor = None
        for t1 in lst:
            for t2 in lst:
                if t1 is not t2 and t1["f"].dot(t2["f"]) < -0.6:  # cruce completo
                    caida = t1["dz"] - t2["dz"]
                    if caida > 0 and (not mejor or caida > mejor[0]):
                        mejor = (caida, t1, t2)
        for t1 in lst:  # calle que llega desde arriba y muere en la nuestra
            if t1["dz"] > 0 and (not mejor or t1["dz"] > mejor[0]):
                otro = [t2 for t2 in lst if t1["f"].dot(t2["f"]) < -0.6]
                mejor = (t1["dz"], t1, otro[0] if otro else None)
        if mejor:
            candidatos.append((mejor[0], ci, mejor[1], mejor[2]))
    candidatos.sort(key=lambda x: -x[0])
    raudales = []
    for caida, ci, arriba, abajo in candidatos:
        if len(raudales) >= a.raudales:
            break
        if dist_idx(ci, 0) < 60 or any(dist_idx(ci, r["ci"]) < 150 for r in raudales):
            continue
        raudales.append({"ci": ci, "arriba": arriba, "abajo": abajo, "caida": caida,
                         "f": -arriba["f"], "w": arriba["w"]})

    # ---- baches (en zonas) y lomadas
    def libre(i, radio):
        if dist_idx(i, 0) < 40:
            return False
        if any(dist_idx(i, tr["ci"]) < (tr["w"] / 2 + radio) / PASO for tr in trans):
            return False
        return not any(dist_idx(i, r["ci"]) < (r["w"] / 2 + radio + 6) / PASO for r in raudales)

    lomadas = []
    for _ in range(200):
        if len(lomadas) >= a.lomadas:
            break
        i = random.randrange(n)
        if libre(i, 12) and all(dist_idx(i, j) > 70 / PASO for j in lomadas):
            lomadas.append(i)
    baches = []  # (centro2d, radio, profundidad)
    zonas = 0
    for _ in range(400):
        if zonas >= a.zonas_baches:
            break
        i = random.randrange(n)
        if not libre(i, 10) or any(dist_idx(i, j) < 15 / PASO for j in lomadas):
            continue
        zonas += 1
        for _ in range(random.randint(4, 7)):
            j = (i + random.randint(-6, 6)) % n
            m = M[j]
            r = random.uniform(0.9, 1.6)
            lat = random.uniform(-(m["w"] / 2 - r - 0.6), m["w"] / 2 - r - 0.6)
            baches.append((m["p"] + m["nrm"] * lat, r, random.uniform(0.14, 0.22)))
    kdb = kdtree.KDTree(max(1, len(baches)))
    for k, (c, r, d) in enumerate(baches):
        kdb.insert(v3(c, 0), k)
    kdb.balance()

    def ajuste(i, p2):
        """Desplazamiento vertical y textura especial de la calzada en un punto."""
        dzv, tex = 0.0, None
        for j in lomadas:
            ds = abs(M[i]["s"] - M[j]["s"])
            ds = min(ds, total - ds)
            if ds < LOMADA_MEDIO_LARGO:
                dzv += LOMADA_ALTO * math.cos(math.pi / 2 * ds / LOMADA_MEDIO_LARGO) ** 2
                tex = "gtasu_lomada.png"
        if M[i]["emp"] and tex is None:  # piedras irregulares
            dzv += random.uniform(-EMPEDRADO_RUGOSIDAD, EMPEDRADO_RUGOSIDAD)
        if baches:
            for (_, k, d) in kdb.find_range(v3(p2, 0), 1.7):
                c, r, prof = baches[k]
                if d < r:
                    dzv -= prof * (1 - (d / r) ** 2)
                    if d < r * 0.85:
                        tex = "gtasu_bache.png"
        return dzv, tex

    # ---- calzada principal (subdividida para baches y lomadas)
    malla = Malla(mats)
    filas, info = [], []
    for i, m in enumerate(M):
        fila, finfo = [], []
        for c in range(COLUMNAS + 1):
            lat = -m["w"] / 2 + m["w"] * c / COLUMNAS
            p2 = m["p"] + m["nrm"] * lat
            dzv, tex = (0.0, None) if c in (0, COLUMNAS) else ajuste(i, p2)
            fila.append(malla.v(v3(p2, m["z"] + dzv)))
            finfo.append(tex)
        filas.append(fila); info.append(finfo)
    n_baches_caras = 0
    for i in range(n):
        j = (i + 1) % n
        m = M[i]
        for c in range(COLUMNAS):
            texs = [info[i][c], info[i][c + 1], info[j][c], info[j][c + 1]]
            if texs.count("gtasu_bache.png") >= 3:
                tex = "gtasu_bache.png"; n_baches_caras += 1
            elif texs.count("gtasu_lomada.png") >= 2:
                tex = "gtasu_lomada.png"
            else:
                tex = TEX["empedrado"] if m["emp"] else TEX["asfalto"]
            s0, s1 = m["s"], m["s"] + (M[j]["p"] - m["p"]).length
            f0, f1 = c / COLUMNAS, (c + 1) / COLUMNAS
            malla.cara((filas[i][c], filas[j][c], filas[j][c + 1], filas[i][c + 1]), tex,
                       (uv_calzada(tex, s0, f0, m["w"]), uv_calzada(tex, s1, f0, m["w"]),
                        uv_calzada(tex, s1, f1, m["w"]), uv_calzada(tex, s0, f1, m["w"])))
    malla.objeto("calzada")

    # ---- calles transversales (calzada + veredas)
    malla, mver = Malla(mats), Malla(mats)
    for tr in trans:
        m = M[tr["ci"]]
        ns = m["nrm"] * tr["lado"]
        fd = tr["f"].dot(ns)

        def borde(o):  # punto del eje desplazado o, sobre el borde de nuestra calzada
            sa = (m["w"] / 2 - o * tr["perp"].dot(ns)) / fd
            return max(sa, tr["s0"] * 0.6)  # nunca arrancar del otro lado de la calle principal

        pasos = 10
        filas_t = []
        for k in range(pasos + 1):
            fila = []
            for o in (-tr["w"] / 2, tr["w"] / 2):
                sa = borde(o)
                sb = sa + (tr["L"] - sa) * k / pasos
                p2 = tr["c"] + tr["perp"] * o + tr["f"] * sb
                fila.append((p2, tr_z(tr, sb, p2)))
            filas_t.append(fila)
        tex = TEX["empedrado"] if tr["emp"] else TEX["asfalto"]
        for k in range(pasos):
            (a0, za0), (b0, zb0) = filas_t[k]
            (a1, za1), (b1, zb1) = filas_t[k + 1]
            vs = [malla.v(v3(a0, za0)), malla.v(v3(a1, za1)), malla.v(v3(b1, zb1)), malla.v(v3(b0, zb0))]
            va, vb = (a0 - tr["c"]).dot(tr["f"]) / 4, (a1 - tr["c"]).dot(tr["f"]) / 4
            sa_, sb_ = va * 4, vb * 4
            malla.cara(vs, tex, (uv_calzada(tex, sa_, 0, tr["w"]), uv_calzada(tex, sb_, 0, tr["w"]),
                                 uv_calzada(tex, sb_, 1, tr["w"]), uv_calzada(tex, sa_, 1, tr["w"])))
            # veredas a ambos lados de la transversal
            for (p0_, z0_), (p1_, z1_), sgn in (((a0, za0), (a1, za1), -1), ((b0, zb0), (b1, zb1), 1)):
                q0, q1 = p0_ + tr["perp"] * sgn * VEREDA, p1_ + tr["perp"] * sgn * VEREDA
                sobre_calle = False
                for qq in (p0_, p1_, q0, q1):  # ninguna vereda encima de la calzada principal
                    ii, dd = cerca(qq)
                    if dd < M[ii]["w"] / 2 + 0.3:
                        sobre_calle = True
                if sobre_calle:
                    continue
                base = [mver.v(v3(p0_, z0_)), mver.v(v3(p1_, z1_))]
                top = [mver.v(v3(p0_, z0_ + CORDON)), mver.v(v3(p1_, z1_ + CORDON))]
                ext = [mver.v(v3(q0, z0_ + CORDON)), mver.v(v3(q1, z1_ + CORDON))]
                mver.cara((base[0], base[1], top[1], top[0]), TEX["vereda"], ((0, va), (0, vb), (0.05, vb), (0.05, va)))
                mver.cara((top[0], top[1], ext[1], ext[0]), TEX["vereda"], ((0, va), (0, vb), (1, vb), (1, va)))
    if trans:
        malla.objeto("transversales")

    # ---- cordón + vereda de la calle principal (con huecos en las esquinas)
    for lado in (1, -1):
        base, top, ext = [], [], []
        for m in M:
            e = m["p"] + lado * m["nrm"] * m["w"] / 2
            x = m["p"] + lado * m["nrm"] * (m["w"] / 2 + VEREDA)
            base.append(mver.v(v3(e, m["z"]))); top.append(mver.v(v3(e, m["z"] + CORDON)))
            ext.append(mver.v(v3(x, m["z"] + CORDON)))
        for i in range(n):
            j = (i + 1) % n
            mid = M[i]["p"] + lado * M[i]["nrm"] * (M[i]["w"] / 2 + VEREDA / 2)
            if en_transversal(mid, margen=0.0):
                continue  # hueco para la calle transversal
            v0, v1 = M[i]["s"] / 3.0, (M[i]["s"] + PASO) / 3.0
            for (a0, a1), (u0, u1) in (((base, top), (0, CORDON / 3)), ((top, ext), (0, VEREDA / 3))):
                mver.cara((a0[i], a0[j], a1[j], a1[i]), TEX["vereda"], ((u0, v0), (u0, v1), (u1, v1), (u1, v0)))
    mver.objeto("veredas", normales=True)

    def z_terreno(p2, i):
        """Terreno que acompaña la pendiente de las transversales (sin escalones)."""
        z = M[i]["z"] + CORDON
        mejor_peso, z_tr = 0.0, z
        for tr in trans:
            d = p2 - tr["c"]
            al, pe = d.dot(tr["f"]), abs(d.dot(tr["perp"]))
            if al < -2.0 or al > tr["L"] + 25:
                continue
            borde = tr["w"] / 2 + VEREDA
            peso = 1.0 if pe <= borde else max(0.0, 1.0 - (pe - borde) / 15.0)
            peso *= 1.0 if al <= tr["L"] else max(0.0, 1.0 - (al - tr["L"]) / 25.0)
            peso = peso * peso * (3 - 2 * peso)  # transición suave
            if peso > mejor_peso:
                mejor_peso = peso
                z_tr = tr_z(tr, al, p2) + CORDON
        return z + (z_tr - z) * mejor_peso

    # ---- terreno con huecos bajo calles y veredas
    xs = [m["p"].x for m in M]; ys = [m["p"].y for m in M]
    x0, x1 = min(xs) - TERRENO_MAX, max(xs) + TERRENO_MAX
    y0, y1 = min(ys) - TERRENO_MAX, max(ys) + TERRENO_MAX
    nx, ny = int((x1 - x0) / CELDA) + 1, int((y1 - y0) / CELDA) + 1
    malla = Malla(mats)
    grid, ok_v = {}, {}
    for ix in range(nx + 1):
        for iy in range(ny + 1):
            p2 = Vector((x0 + ix * CELDA, y0 + iy * CELDA))
            i, d = cerca(p2)
            bueno = (M[i]["w"] / 2 + 1.0 <= d <= TERRENO_MAX and not en_transversal(p2, margen=1.0)
                     and not es_rio(p2))
            ok_v[(ix, iy)] = (bueno, i, p2)
    for ix in range(nx):
        for iy in range(ny):
            esq = [(ix, iy), (ix + 1, iy), (ix + 1, iy + 1), (ix, iy + 1)]
            if not all(ok_v[e][0] for e in esq):
                continue
            vs = []
            for e in esq:
                if e not in grid:
                    _, i, p2 = ok_v[e]
                    grid[e] = malla.v(v3(p2, z_terreno(p2, i) - 0.05))
                vs.append(grid[e])
            malla.cara(vs, TEX["terreno"], [(vv.co.x / 6, vv.co.y / 6) for vv in vs])
    # suelo lejano continuo (celdas de 6 m) bajo todo lo demás: sin escalones ni caídas
    CL = 6.0
    X0, X1, Y0, Y1 = x0 - 150, x1 + 150, y0 - 150, y1 + 150
    nxl, nyl = int((X1 - X0) / CL) + 1, int((Y1 - Y0) / CL) + 1
    lej = {}
    for ix in range(nxl + 1):
        for iy in range(nyl + 1):
            p2 = Vector((X0 + ix * CL, Y0 + iy * CL))
            i, d = cerca(p2)
            cerca_calle = (d < M[i]["w"] / 2 + VEREDA + 4 or en_transversal(p2, margen=VEREDA + 4)
                           or es_rio(p2))
            lej[(ix, iy)] = (not cerca_calle, p2, z_terreno(p2, i) - 0.12)
    vl = {}
    for ix in range(nxl):
        for iy in range(nyl):
            esq = [(ix, iy), (ix + 1, iy), (ix + 1, iy + 1), (ix, iy + 1)]
            if not all(lej[e][0] for e in esq):
                continue
            vs = []
            for e in esq:
                if e not in vl:
                    _, p2, z = lej[e]
                    vl[e] = malla.v(v3(p2, z))
                vs.append(vl[e])
            malla.cara(vs, TEX["terreno"], [(vv.co.x / 6, vv.co.y / 6) for vv in vs])
    zmin = min(m["z"] for m in M) - 0.4
    B = 400.0
    if a.rio:
        zmin -= 0.6
    vs = [malla.v((x0 - B, y0 - B, zmin)), malla.v((x1 + B, y0 - B, zmin)),
          malla.v((x1 + B, y1 + B, zmin)), malla.v((x0 - B, y1 + B, zmin))]
    malla.cara(vs, "oceanicWater.png" if a.rio else TEX["terreno"],
               [(vv.co.x / (20 if a.rio else 6), vv.co.y / (20 if a.rio else 6)) for vv in vs])
    malla.objeto("terreno")

    # ---- casas con fachadas (frente a la calle principal y a las transversales)
    malla = Malla(mats)
    puestas = []  # cuadriláteros de las casas ya colocadas

    def casa_valida(esquinas, propia):
        q = list(esquinas)
        pts_ctrl = q + [(q[k] + q[(k + 1) % 4]) / 2 for k in range(4)] + [(q[0] + q[2]) / 2]
        for c in pts_ctrl:
            ii, dist = cerca(c)
            if dist < M[ii]["w"] / 2 + VEREDA + 0.2 or es_rio(c):
                return False
            for tr in trans:
                if tr is propia:
                    continue
                d = c - tr["c"]
                al, pe = d.dot(tr["f"]), abs(d.dot(tr["perp"]))
                if -2.0 < al < tr["L"] + 30 and pe < tr["w"] / 2 + VEREDA + 0.3:
                    return False
            if propia is not None:
                d = c - propia["c"]
                if abs(d.dot(propia["perp"])) < propia["w"] / 2 + VEREDA + 0.1 and d.dot(propia["f"]) > -2:
                    return False
        for otra in puestas:
            if any(dentro(c, otra) for c in pts_ctrl) or any(dentro(c, q) for c in otra):
                return False
        return True

    def cartel_fachada(p_a, p_b, nrm, zf, tex, ancho, alto, z_centro, salida=0.1):
        """Placa sobre la fachada, legible desde la calle (nrm apunta hacia adentro)."""
        mirada = nrm  # quien mira desde la calle mira hacia +nrm
        derecha = Vector((mirada.y, -mirada.x))
        c = (p_a + p_b) / 2 - nrm * salida
        a_, b_ = c - derecha * ancho / 2, c + derecha * ancho / 2
        q = [malla.v(v3(a_, z_centro - alto / 2)), malla.v(v3(b_, z_centro - alto / 2)),
             malla.v(v3(b_, z_centro + alto / 2)), malla.v(v3(a_, z_centro + alto / 2))]
        malla.cara(q, tex, ((0, 0), (1, 0), (1, 1), (0, 1)))

    def precinto_fachada(p_a, p_b, nrm, zf):
        """Dos cintas de precinto policial cruzadas delante de la entrada."""
        mirada = nrm
        derecha = Vector((mirada.y, -mirada.x))
        c = (p_a + p_b) / 2 - nrm * 0.25
        an = min(5.0, (p_b - p_a).length - 0.6)
        for z_izq, z_der, desp in ((zf + 0.4, zf + 2.4, 0.0), (zf + 2.4, zf + 0.4, 0.03)):
            a_, b_ = c - derecha * an / 2 - nrm * desp, c + derecha * an / 2 - nrm * desp
            q = [malla.v(v3(a_, z_izq - 0.12)), malla.v(v3(b_, z_der - 0.12)),
                 malla.v(v3(b_, z_der + 0.12)), malla.v(v3(a_, z_izq + 0.12))]
            malla.cara(q, "gtasu_precinto.png", ((0, 0), (an / 3.5, 0), (an / 3.5, 1), (0, 1)))

    especiales = {"banco": False}

    def poner_casa(p_a, p_b, nrm, fondo, z_base, es_calle_principal=False, s_pos=0.0):
        esquinas = [p_a, p_b, p_b + nrm * fondo, p_a + nrm * fondo]
        zf = z_base + CORDON
        zb = zf - 0.5
        pisos = random.choice([1, 1, 1, 2, 2, 2, 2, 3, 3, 4, 6, 10, 14])
        z1 = zf + PLANTA_BAJA
        z2 = z1 + PISO * (pisos - 1)
        col = random.randrange(N_COLORES)
        Bv = [malla.v(v3(c, zb)) for c in esquinas]
        P1 = [malla.v(v3(c, z1)) for c in esquinas]
        P2 = [malla.v(v3(c, z2)) for c in esquinas] if pisos > 1 else P1
        off = random.uniform(0, 1)
        u0, u1 = off, off + (p_b - p_a).length / FACHADA_ANCHO
        malla.cara((Bv[0], Bv[1], P1[1], P1[0]), "gtasu_fachada_pb_%d.png" % col,
                   ((u0, -0.5 / PLANTA_BAJA), (u1, -0.5 / PLANTA_BAJA), (u1, 1), (u0, 1)))
        if pisos > 1:
            malla.cara((P1[0], P1[1], P2[1], P2[0]), "gtasu_fachada_piso_%d.png" % col,
                       ((u0, 0), (u1, 0), (u1, pisos - 1), (u0, pisos - 1)))
        for k in (1, 2, 3):
            Lk = (esquinas[(k + 1) % 4] - esquinas[k]).length / 4
            malla.cara((Bv[k], Bv[(k + 1) % 4], P2[(k + 1) % 4], P2[k]), "gtasu_pared_%d.png" % col,
                       ((0, zb / 4), (Lk, zb / 4), (Lk, z2 / 4), (0, z2 / 4)))
        malla.cara((P2[3], P2[2], P2[1], P2[0]), "gtasu_techo.png",
                   [(c.x / 8, c.y / 8) for c in (esquinas[3], esquinas[2], esquinas[1], esquinas[0])])
        puestas.append(esquinas)
        frente = (p_b - p_a).length
        if (es_calle_principal and not especiales["banco"] and frente >= 9 and pisos >= 2
                and s_pos > 120):
            # el banco intervenido (parodia): cartel grande + precinto policial
            cartel_fachada(p_a, p_b, nrm, zf, "gtasu_banco.png", min(6.0, frente - 1), 1.5, zf + 2.6)
            precinto_fachada(p_a, p_b, nrm, zf)
            especiales["banco"] = True
            cen = (p_a + p_b) / 2
            ojo = cen - nrm * 13 + Vector((nrm.y, -nrm.x)) * 4
            especiales["banco_vista"] = {"nombre": "banco", "ojo": [ojo.x, ojo.y, zf + 2.0],
                                         "mira": [cen.x, cen.y, zf + 2.0]}
        elif random.random() < PROB_NEGOCIO and frente >= 4:
            tex = "gtasu_negocio_%d.png" % random.randrange(N_NEGOCIOS)
            cartel_fachada(p_a, p_b, nrm, zf, tex, min(4.0, frente - 1), 1.0, zf + 2.75)

    def fila_de_casas(muestras, w_calle, propia):
        """muestras: [(p2, tangente, z)] a lo largo de una calle; casas a ambos lados."""
        total_c = 0
        for lado in (1, -1):
            i = 0
            while i < len(muestras) - 2:
                frente = random.uniform(8, 16)
                j = min(len(muestras) - 1, i + max(1, int(frente / PASO)))
                (pa, ta, za), (pb, tb, zb_) = muestras[i], muestras[j]
                dirv = pb - pa
                if dirv.length < frente * 0.6 or ta.angle(tb) > math.radians(10):
                    i += 2; continue
                dirv.normalize()
                nrm = Vector((-dirv.y, dirv.x)) * lado
                retiro = w_calle / 2 + VEREDA + random.uniform(0.2, 1.2)
                p_a = pa + nrm * retiro
                p_b = pb - dirv * random.uniform(0.2, 1.0) + nrm * retiro
                if lado == -1:
                    p_a, p_b = p_b, p_a  # la fachada (cara 0) siempre mira a la calle
                fondo = random.uniform(12, 20)
                esq = [p_a, p_b, p_b + nrm * fondo, p_a + nrm * fondo]
                if casa_valida(esq, propia):
                    poner_casa(p_a, p_b, nrm, fondo, min(za, zb_), propia is None, i * PASO)
                    total_c += 1
                i = j
        return total_c

    casas = fila_de_casas([(m["p"], m["t"], m["z"]) for m in M], max(m["w"] for m in M), None)
    for tr in trans:
        m = M[tr["ci"]]
        s0 = m["w"] / 2 + VEREDA + 1.0
        muestras = [(tr["c"] + tr["f"] * sv, tr["f"], tr_z(tr, sv))
                    for sv in [s0 + k * PASO for k in range(int((tr["L"] + 8 - s0) / PASO))]]
        casas += fila_de_casas(muestras, tr["w"], tr)
    casas_ob = malla.objeto("casas", normales=True)

    # ---- raudales: agua marrón que baja por la transversal y cruza la calle
    malla = Malla(mats)
    tan_inc = math.tan(math.radians(RAUDAL_INCLINACION))
    for r in raudales:
        m = M[r["ci"]]
        f, perp = r["f"], Vector((-r["f"].y, r["f"].x))
        sgn = 1 if f.dot(m["nrm"]) > 0 else -1  # hacia qué lado de nuestra calle corre
        L_up = r["arriba"]["L"]
        L_dn = r["abajo"]["L"] if r["abajo"] else m["w"] / 2 - 0.3  # sin calle enfrente: hasta el cordón
        w_calle_t = r["w"]  # en la transversal, el agua ocupa solo la calzada
        cols, paso_f = 8, 1.5
        k0, k1 = -int(L_up / paso_f), int(L_dn / paso_f)
        filas_r = []
        for k in range(k0, k1 + 1):
            sf = k * paso_f
            fila = []
            # sobre nuestra calle se desparrama 6 m más que el ancho de la transversal
            w_fila = w_calle_t if sf < -(m["w"] / 2 + 0.5) or sf > m["w"] / 2 + 0.5 else w_calle_t + 6.0
            for c in range(cols + 1):
                o = -w_fila / 2 + w_fila * c / cols
                p2 = m["p"] + f * sf + perp * o
                ii, _ = cerca(p2)
                mm = M[ii]
                t = (p2 - mm["p"]).dot(mm["nrm"]) * sgn  # + = aguas abajo
                t = max(-mm["w"] / 2, min(mm["w"] / 2, t))
                h = 0.05 + tan_inc * (mm["w"] / 2 - t)
                fila.append((malla.v(v3(p2, z_suelo(p2) + h)), sf, o))
            filas_r.append(fila)
        for k in range(len(filas_r) - 1):
            for c in range(cols):
                q = (filas_r[k][c], filas_r[k + 1][c], filas_r[k + 1][c + 1], filas_r[k][c + 1])
                malla.cara([x[0] for x in q], "gtasu_raudal.png", [(x[1] / 4, x[2] / 4) for x in q])
        if r["abajo"] is None:
            # el agua choca con el cordón de enfrente y baja pegada a él, en el sentido de la carrera
            largo_c = int(40 / PASO)
            i_ini = r["ci"] - int(r["w"] / 2 / PASO)
            filas_c = []
            for k in range(largo_c + 1):
                mm = M[(i_ini + k) % n]
                frac = k / largo_c
                ancho = mm["w"] * (0.6 * (1 - frac) + 0.12 * frac)  # se va angostando
                fila = []
                for c in range(5):
                    t = mm["w"] / 2 - 0.05 - ancho * c / 4  # desde el cordón hacia el centro
                    p2 = mm["p"] + mm["nrm"] * sgn * t
                    h = 0.05 + tan_inc * (ancho * c / 4)  # inclinada hacia el cordón
                    fila.append((malla.v(v3(p2, mm["z"] + h)), mm["s"], ancho * c / 4))
                filas_c.append(fila)
            for k in range(largo_c):
                for c in range(4):
                    q = (filas_c[k][c], filas_c[k + 1][c], filas_c[k + 1][c + 1], filas_c[k][c + 1])
                    malla.cara([x[0] for x in q], "gtasu_raudal.png", [(x[1] / 4, x[2] / 4) for x in q])
    objetos_agua = []
    if raudales:
        # agua visible: objeto aparte que el motor muestra solo durante la tormenta
        vis = Malla(mats)
        vis.bm = malla.bm.copy()
        vis.uv = vis.bm.loops.layers.uv.active
        vis.idx = {"gtasu_raudal.png": 0}
        for vv in vis.bm.verts:
            vv.co.z += 0.02
        ob_vis = vis.objeto("gtasu_raudal_agua")
        for o in bpy.context.scene.objects:
            o.select_set(False)
        ob_vis.select_set(True)
        bpy.context.view_layer.objects.active = ob_vis
        bpy.ops.screen.spm_export(localsp=False, filepath=os.path.join(carpeta, "gtasu_raudal_agua.spm"),
                                  selection_type="selected", export_tangent=False)
        ob_vis["type"] = "ignore"
        objetos_agua.append(
            '  <object id="gtasu_raudal_agua" type="animation" xyz="0.00 0.00 0.00" hpr="0.0 0.0 0.0" '
            'scale="1.00 1.00 1.00" interaction="ghost" model="gtasu_raudal_agua.spm" skeletal-animation="false">\n'
            '    <animated-texture name="gtasu_raudal.png" dx="%.5f"/>\n  </object>\n' % -RAUDAL_VELOCIDAD)
        # superficie física invisible (con el material del raudal) en la pista
        malla.idx = {"gtasu_raudal_fisica.png": 0}
        malla.objeto("raudales")

    # ---- carteles con el nombre de las calles (uno por esquina)
    malla = Malla(mats)
    carteles = 0
    hechos = set()
    for tr in trans:
        if tr["ci"] in hechos:
            continue
        hechos.add(tr["ci"])
        i = (tr["ci"] - int((tr["w"] / 2 + 2.0) / PASO)) % n  # esquina antes del cruce
        m = M[i]
        base = m["p"] - m["nrm"] * (m["w"] / 2 + 0.7)  # vereda derecha
        z = m["z"] + CORDON
        hgt = 2.9
        # poste
        e = 0.05
        cs = [base + Vector((dx, dy)) for dx, dy in ((-e, -e), (e, -e), (e, e), (-e, e))]
        vb = [malla.v(v3(c, z)) for c in cs]; vt = [malla.v(v3(c, z + hgt)) for c in cs]
        for k in range(4):
            malla.cara((vb[k], vb[(k + 1) % 4], vt[(k + 1) % 4], vt[k]), "gtasu_poste.png", ((0, 0), (1, 0), (1, 1), (0, 1)))
        # dos placas: nuestra calle (paralela a ella) y la transversal (paralela a esa)
        for nombre, d, zc in ((m["attr"]["calle"], m["t"], z + hgt - 0.15), (tr["calle"], tr["f"], z + hgt - 0.45)):
            if nombre == "(sin nombre)":
                continue
            tex = "gtasu_cartel_%s.png" % slug(nombre)
            if not os.path.exists(os.path.join(carpeta, tex)):
                continue
            d = d.normalized(); nn = Vector((-d.y, d.x))
            c0 = base + d * 0.05
            a_, b_ = c0 - d * 0.5, c0 + d * 0.5
            for cara, desp in ((0, 0.02), (1, -0.02)):  # doble faz
                pa, pb = a_ + nn * desp, b_ + nn * desp
                q = [malla.v(v3(pa, zc - 0.125)), malla.v(v3(pb, zc - 0.125)),
                     malla.v(v3(pb, zc + 0.125)), malla.v(v3(pa, zc + 0.125))]
                if cara == 0:
                    malla.cara((q[1], q[0], q[3], q[2]), tex, ((0, 0), (1, 0), (1, 1), (0, 1)))
                else:
                    malla.cara(q, tex, ((0, 0), (1, 0), (1, 1), (0, 1)))
        carteles += 1
    if carteles:
        malla.objeto("carteles")

    # ---- columnas de luz y maraña de cables
    malla_col, malla_cab = Malla(mats), Malla(mats)
    columnas = []  # (i, lado, p2, z_base)
    faroles = []   # posiciones de las luces (solo de noche)
    for lado_col in (-1, 1):  # columnas en las dos veredas
        i = random.randrange(15)
        while i < n:
            m = M[i]
            p2 = m["p"] + lado_col * m["nrm"] * (m["w"] / 2 + VEREDA - 0.35)
            if not en_transversal(p2, margen=VEREDA + 1.5) and dist_idx(i, 0) > 8 and not sobre_calzada(p2):
                columnas.append((i, lado_col, p2, m["z"] + CORDON))
                i += int(random.uniform(22, 32) / PASO)
            else:
                i += int(4 / PASO)
    col_trans = []  # columnas en las calles transversales
    for tr in trans:
        for sv in (tr["s0"] + VEREDA + 6, tr["s0"] + VEREDA + 20):
            if sv < tr["L"] + 4:
                p2 = tr["c"] + tr["f"] * sv + tr["perp"] * (tr["w"] / 2 + VEREDA - 0.35)
                if sobre_calzada(p2):
                    continue
                col_trans.append((tr["ci"], 1, p2, tr_z(tr, sv, p2) + CORDON, tr))
    ALTO_COL = 9.0

    def caja_simple(mm, c2, z0, z1, ex, ey, tex, rot=None):
        cs = [Vector((dx * ex, dy * ey)) for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        if rot is not None:
            cs = [Vector((v.x * rot.x - v.y * rot.y, v.x * rot.y + v.y * rot.x)) for v in cs]
        cs = [c2 + v for v in cs]
        vb = [mm.v(v3(c, z0)) for c in cs]; vt = [mm.v(v3(c, z1)) for c in cs]
        for k in range(4):
            mm.cara((vb[k], vb[(k + 1) % 4], vt[(k + 1) % 4], vt[k]), tex, ((0, 0), (1, 0), (1, 1), (0, 1)))
        mm.cara((vt[0], vt[1], vt[2], vt[3]), tex, ((0, 0), (1, 0), (1, 1), (0, 1)))

    for (ci, _, p2, zb, tr) in col_trans:
        caja_simple(malla_col, p2, zb - 0.3, zb + ALTO_COL, 0.14, 0.14, TEX["vereda"])
    if a.noche:  # faroles: brazo hacia la calle y foco encendido en cada columna de la avenida
        ruta_farol = os.path.join(a.assets, "textures", "gtasu_farol.png")
        if not os.path.exists(ruta_farol):
            from PIL import Image as _Im, ImageDraw as _Dr
            im = _Im.new("RGB", (64, 64), (255, 214, 140)); dd = _Dr.Draw(im)
            dd.ellipse([8, 8, 56, 56], fill=(255, 244, 215))
            im.save(ruta_farol)
        for (i, lado, p2, zb) in columnas:
            dirc = -lado * M[i]["nrm"]                     # hacia el centro de la calle
            fin = p2 + dirc * 2.0
            zt = zb + ALTO_COL - 0.7
            caja_simple(malla_col, p2 + dirc * 1.0, zt - 0.08, zt + 0.04, 1.0, 0.05, TEX["vereda"], rot=dirc)
            caja_simple(malla_col, fin, zt - 0.22, zt - 0.06, 0.32, 0.16, "gtasu_farol.png", rot=dirc)
            faroles.append(v3(fin, zt - 0.9))
    for k, (i, lado, p2, zb) in enumerate(columnas):
        m = M[i]
        caja_simple(malla_col, p2, zb - 0.3, zb + ALTO_COL, 0.14, 0.14, TEX["vereda"])
        caja_simple(malla_col, p2, zb + ALTO_COL - 0.5, zb + ALTO_COL - 0.35, 0.9, 0.07, TEX["vereda"], rot=m["nrm"])
        if k % 4 == 1:  # transformador
            caja_simple(malla_col, p2 - lado * m["nrm"] * 0.45, zb + 6.6, zb + 7.8, 0.35, 0.35, "gtasu_poste.png")

    def cable(a, b, sag, grosor=0.035):
        """Cable colgante entre a y b (Vector 3D): dos cintas en cruz para que se vea desde cualquier ángulo."""
        segs = 8
        pts = []
        for j in range(segs + 1):
            u = j / segs
            q = a.lerp(b, u)
            q.z -= sag * 4 * u * (1 - u)
            pts.append(q)
        negro = caos_urbano.uv_celda(37)
        for j in range(segs):
            p0, p1 = pts[j], pts[j + 1]
            d = (p1 - p0)
            lat = Vector((-d.y, d.x, 0))
            lat = lat.normalized() * grosor if lat.length > 1e-6 else Vector((grosor, 0, 0))
            up = Vector((0, 0, grosor))
            for off in (lat, up):
                vs = [malla_cab.v(p0 - off), malla_cab.v(p1 - off), malla_cab.v(p1 + off), malla_cab.v(p0 + off)]
                malla_cab.cara(vs, "gtasu_paleta.png", (negro,) * 4)

    por_lado = {1: sorted([c for c in columnas if c[1] == 1]), -1: sorted([c for c in columnas if c[1] == -1])}
    for lado, lst in por_lado.items():
        for k in range(len(lst)):
            i, _, p2, zb = lst[k]
            i2, _, q2, zb2 = lst[(k + 1) % len(lst)]
            if (q2 - p2).length < 50:  # tramo entre columnas consecutivas: muchos cables
                for _ in range(random.randint(8, 12)):
                    h = random.uniform(6.0, 8.8)
                    cable(v3(p2, zb + h), v3(q2, zb2 + h + random.uniform(-0.4, 0.4)),
                          random.uniform(0.4, 1.8), random.choice((0.025, 0.035, 0.05)))
    for k, (i, lado, p2, zb) in enumerate(columnas):
        m = M[i]
        if random.random() < 0.65:  # cables que cruzan la calle (a veces en diagonal: se cruzan entre sí)
            otros = por_lado[-lado]
            if otros:
                j = min(range(len(otros)), key=lambda t: dist_idx(otros[t][0], i))
                for _ in range(random.randint(1, 3)):
                    jj = (j + random.choice((-1, 0, 0, 1))) % len(otros)
                    _, _, q2, zb2 = otros[jj]
                    if (q2 - p2).length < 45:
                        cable(v3(p2, zb + random.uniform(6.5, 8.5)), v3(q2, zb2 + random.uniform(6.5, 8.5)),
                              random.uniform(0.8, 2.2), 0.03)
        if random.random() < 0.6:  # acometida hasta una casa de enfrente
            frente = m["p"] - lado * m["nrm"] * (m["w"] / 2 + VEREDA + 0.6) + m["t"] * random.uniform(-6, 6)
            cable(v3(p2, zb + 7.2), v3(frente, m["z"] + random.uniform(4.5, 5.8)), random.uniform(0.6, 1.4), 0.025)
        if random.random() < 0.5:  # acometida a la casa de este lado
            casa = m["p"] + lado * m["nrm"] * (m["w"] / 2 + VEREDA + 0.6) + m["t"] * random.uniform(-8, 8)
            cable(v3(p2, zb + 6.8), v3(casa, m["z"] + random.uniform(4.0, 5.5)), random.uniform(0.3, 0.8), 0.025)
        if random.random() < 0.35:  # rulo de cable sobrante colgando de la columna
            c = v3(p2 - lado * m["nrm"] * 0.25, zb + 5.6)
            for a_ in range(6):
                t0, t1 = a_ / 6 * 2 * math.pi, (a_ + 1) / 6 * 2 * math.pi
                cable(c + Vector((0.3 * math.cos(t0) * m["t"].x, 0.3 * math.cos(t0) * m["t"].y, 0.3 * math.sin(t0))),
                      c + Vector((0.3 * math.cos(t1) * m["t"].x, 0.3 * math.cos(t1) * m["t"].y, 0.3 * math.sin(t1))), 0.0)
    # transversales: cables desde sus columnas hasta las de la calle principal
    for (ci, _, p2, zb, tr) in col_trans:
        cercanas = sorted(columnas, key=lambda c: (c[2] - p2).length)[:2]
        for (_, _, q2, zb2) in cercanas:
            if (q2 - p2).length < 45:
                for _ in range(random.randint(3, 6)):
                    cable(v3(p2, zb + random.uniform(6.2, 8.6)), v3(q2, zb2 + random.uniform(6.2, 8.6)),
                          random.uniform(0.6, 1.8), 0.03)
    if columnas:
        malla_col.objeto("columnas")
        ob_c = malla_cab.objeto("gtasu_cables")
        for o in bpy.context.scene.objects:
            o.select_set(False)
        ob_c.select_set(True)
        bpy.context.view_layer.objects.active = ob_c
        bpy.ops.screen.spm_export(localsp=False, filepath=os.path.join(carpeta, "gtasu_cables.spm"),
                                  selection_type="selected", export_tangent=False)
        ob_c["type"] = "ignore"  # se queda en el .blend para revisarlo, el exportador lo salta

    # ---- árboles en las veredas (nodos de la biblioteca de STK) y mangos caídos
    arboles, mangos = [], []
    for lado in (1, -1):
        i = random.randrange(10)
        while i < n:
            m = M[i]
            p2 = m["p"] + lado * m["nrm"] * (m["w"] / 2 + VEREDA - 0.9)
            libre_ok = (not en_transversal(p2, margen=VEREDA + 3) and
                        all(dist_idx(i, r["ci"]) > (r["w"] / 2 + 8) / PASO for r in raudales) and
                        all((p2 - c[2]).length > 2.5 for c in columnas))
            if libre_ok:
                nombre, smin, smax = random.choice(ARBOLES)
                arboles.append((nombre, p2.x, p2.y, m["z"] + CORDON, random.uniform(0, 360), random.uniform(smin, smax)))
                if nombre != "hd_palmTree_a" and random.random() < 0.3 and dist_idx(i, 0) > 30:
                    for _ in range(random.randint(1, 2)):  # mangos que cayeron a la calle
                        j = (i + random.randint(-3, 3)) % n
                        mj = M[j]
                        q = mj["p"] + lado * mj["nrm"] * (mj["w"] / 2 - random.uniform(0.6, 2.2))
                        mangos.append(v3(q, mj["z"] + 0.3))
            i += int(random.uniform(9, 20) / PASO)

    # ---- caos urbano: colectivos parados, perros, peatones, autos y motos
    objetos_caos, zonas_colectivo, resumen_caos = caos_urbano.generar({
        "M": M, "n": n, "trans": trans, "raudales": raudales, "lomadas": lomadas, "tr_z": tr_z, "z_suelo": z_suelo, "en_transversal": en_transversal,
        "obstaculos": [Vector((a_[1], a_[2])) for a_ in arboles] + [c_[2] for c_ in columnas] + [c_[2] for c_ in col_trans],
        "dist_idx": dist_idx, "carpeta": carpeta, "mats": mats,
        "VEREDA": VEREDA, "CORDON": CORDON, "PASO": PASO})

    # ---- driveline principal (más angosta junto a los colectivos parados: la IA los esquiva)
    def ancho_driveline(i, m):
        hw_l = hw_r = m["w"] / 2 - 1.1  # margen para vehículos anchos
        for zi, medio, lado, limite in zonas_colectivo:
            if dist_idx(i, zi) <= medio + int(8 / PASO):
                if lado == 1:
                    hw_l = min(hw_l, limite)
                else:
                    hw_r = min(hw_r, limite)
        return hw_l, hw_r
    bm = bmesh.new()
    idxs = list(range(0, n, 6))
    if n - idxs[-1] < 3:
        idxs.pop()
    lv, rv = [], []
    anchos = [list(ancho_driveline(i, M[i])) for i in idxs]

    def pos(k, lado):
        m = M[idxs[k % len(idxs)]]
        return m["p"] + m["nrm"] * (anchos[k % len(idxs)][0] if lado > 0 else -anchos[k % len(idxs)][1])

    def cruz(o, a_, b_):
        return (a_.x - o.x) * (b_.y - o.y) - (a_.y - o.y) * (b_.x - o.x)

    # enderezar los tramos que se pliegan en esquinas cerradas (si no, el juego cree que el kart
    # está fuera de la calle y lo rescata en bucle)
    arreglados = 0
    for _ in range(25):
        malos = 0
        for k in range(len(idxs)):
            R0, R1, L1, L0 = pos(k, -1), pos(k + 1, -1), pos(k + 1, 1), pos(k, 1)
            s1, s2 = cruz(R0, R1, L1), cruz(R0, L1, L0)
            s3, s4 = cruz(R1, L1, L0), cruz(R1, L0, R0)
            if s1 <= 0 or s2 <= 0 or s3 <= 0 or s4 <= 0:
                malos += 1
                for kk in (k, k + 1):  # achicar ambos lados hacia el centro
                    a_ = anchos[kk % len(idxs)]
                    a_[0] = max(1.5, a_[0] * 0.85); a_[1] = max(1.5, a_[1] * 0.85)
        if not malos:
            break
        arreglados += malos
    for k, i in enumerate(idxs):
        m = M[i]; hw_l, hw_r = anchos[k]
        lv.append(bm.verts.new(v3(m["p"] + m["nrm"] * hw_l, m["z"] + 0.1)))
        rv.append(bm.verts.new(v3(m["p"] - m["nrm"] * hw_r, m["z"] + 0.1)))
    print("DRIVELINE: %d quads, %d correcciones de pliegues" % (len(idxs), arreglados))
    for k in range(len(idxs)):
        bm.edges.new((lv[k], rv[k]))
        if k:
            bm.edges.new((lv[k - 1], lv[k])); bm.edges.new((rv[k - 1], rv[k]))
    m = M[0]; hw = m["w"] / 2 - 0.5; atras = -m["t"] * 1.5
    al = bm.verts.new(v3(m["p"] + atras + m["nrm"] * hw, m["z"] + 0.1))
    ar = bm.verts.new(v3(m["p"] + atras - m["nrm"] * hw, m["z"] + 0.1))
    bm.edges.new((al, lv[0])); bm.edges.new((ar, rv[0]))
    me = bpy.data.meshes.new("driveline_principal"); bm.to_mesh(me); bm.free()
    dl = bpy.data.objects.new("driveline_principal", me)
    bpy.context.scene.collection.objects.link(dl)
    dl["type"] = "main-driveline"; dl["activate"] = "check1"; dl.display_type = "WIRE"

    # ---- línea de control a mitad de vuelta
    m = M[n // 2]; hw = m["w"] / 2 + VEREDA
    bm = bmesh.new()
    c1 = bm.verts.new(v3(m["p"] + m["nrm"] * hw, m["z"]))
    c2 = bm.verts.new(v3(m["p"] - m["nrm"] * hw, m["z"]))
    bm.edges.new((c1, c2))
    me = bpy.data.meshes.new("check1"); bm.to_mesh(me); bm.free()
    ck = bpy.data.objects.new("check1", me)
    bpy.context.scene.collection.objects.link(ck)
    ck["type"] = "check"; ck["name"] = "check1"; ck["activate"] = "lap"; ck.display_type = "WIRE"

    # ---- ítems: una fila cada ~90 m, nitro intercalado, y premio tras cada raudal
    def empty(nombre, pos, tipo):
        e = bpy.data.objects.new(nombre, None)
        e.location = pos; e["type"] = tipo
        bpy.context.scene.collection.objects.link(e)
    filas_items = 0
    s_obj = 50.0
    while s_obj < total - 30:
        i = int(s_obj / PASO) % n
        if all(dist_idx(i, j) > 8 / PASO for j in lomadas) and \
           all(dist_idx(i, r["ci"]) > (r["w"] / 2 + 4) / PASO for r in raudales):
            m = M[i]
            for off in (-0.3, 0.0, 0.3):
                empty("item_%d_%+.1f" % (filas_items, off), v3(m["p"] + m["nrm"] * m["w"] * off, m["z"] + 0.6), "item")
            if filas_items % 2 == 1:
                mm = M[(i + 15) % n]
                lado = random.choice((-0.35, 0.35))
                empty("nitro_%d" % filas_items, v3(mm["p"] + mm["nrm"] * mm["w"] * lado, mm["z"] + 0.6), "nitro_small")
            filas_items += 1
            s_obj += 90.0
        else:
            s_obj += 5.0
    for k, r in enumerate(raudales):  # premio para quien cruza el raudal
        m = M[(r["ci"] + int((r["w"] / 2 + 10) / PASO)) % n]
        empty("nitro_raudal_%d" % k, v3(m["p"], m["z"] + 0.6), "nitro_big")

    for k, q in enumerate(mangos):
        empty("mango_%d" % k, q, "banana")
    if columnas:
        objetos_agua.append('  <object id="gtasu_cables" type="animation" xyz="0.00 0.00 0.00" hpr="0.0 0.0 0.0" '
                            'scale="1.00 1.00 1.00" interaction="ghost" model="gtasu_cables.spm" '
                            'skeletal-animation="false">\n  </object>\n')

    for k, q in enumerate(faroles):  # luz real de cada farol (el motor dibuja las 32 más cercanas)
        objetos_agua.append('  <light id="farol_%d" xyz="%.2f %.2f %.2f" distance="20" energy="5" color="255 180 95"/>\n'
                            % (k, q.x, q.z, q.y))

    # ---- sol
    sol_d = bpy.data.lights.new("sol", "SUN")
    sol = bpy.data.objects.new("sol", sol_d)
    sol.location = (M[0]["p"].x + 200, M[0]["p"].y + 150, 300)
    sol["type"] = "sun"; sol["ambient"] = "120 120 120"; sol["diffuse"] = "255 245 220"; sol["specular"] = "255 255 255"
    if a.noche:  # luna: luz azulada y tenue
        sol["ambient"] = "28 32 54"; sol["diffuse"] = "40 48 82"; sol["specular"] = "60 60 80"
    bpy.context.scene.collection.objects.link(sol)

    # ---- propiedades de la pista
    sc = bpy.context.scene
    props = {
        "is_stk_track": "true", "code": a.code, "name": a.name, "designer": "KartSuncion",
        "groups": "KartSuncion", "music": "hacienda.music", "default_num_laps": a.vueltas,
        "track_version": 7, "arena": "false", "soccer": "false", "cutscene": "false",
        "sky_type": "box",
        "sky_texture1": "generic_lightblue_skybox_north.png", "sky_texture2": "generic_lightblue_skybox_top.png",
        "sky_texture3": "generic_lightblue_skybox_bottom.png", "sky_texture4": "generic_lightblue_skybox_east.png",
        "sky_texture5": "generic_lightblue_skybox_west.png", "sky_texture6": "generic_lightblue_skybox_south.png",
        "camera_far": "1000", "description": datos.get("fuente", ""),
        "weather_type": "gtasu_lluvia", "weather_lightning": "true", "weather_sound": "rain",
        "screenshot": "screenshot.jpg",
    }
    if a.noche:
        for k in ("weather_type", "weather_lightning", "weather_sound"):
            props.pop(k)
        props["duringday"] = "night"
        props["music"] = "SkyVibe-HighFrequency.music"
        for k, cara in enumerate(("north", "top", "bottom", "east", "west", "south")):
            props["sky_texture%d" % (k + 1)] = "generic_dark_skybox_%s.png" % cara
    for k, v in props.items():
        sc[k] = v

    for r in raudales:
        print("RAUDAL: %s cruza %s (cae %.1f m) a %.0f m de la largada"
              % (r["arriba"]["calle"], M[r["ci"]]["attr"]["calle"], r["caida"], M[r["ci"]]["s"]))
    print("PISTA: %.0f m, %d transversales, %d casas, %d árboles, %d carteles, %d baches (%d zonas), "
          "%d lomadas, %d filas de ítems, desnivel %.1f m"
          % (total, len(trans), casas, len(arboles), carteles, len(baches), zonas, len(lomadas),
             filas_items, max(zs) - min(zs)))
    # vistas para revisar la pista con render_vistas.py (cámara a la altura de la del juego)
    def vista(nombre, i_ojo, i_mira, lat=0.0, alto=3.0):
        mo, mm = M[i_ojo % n], M[i_mira % n]
        o = mo["p"] + mo["nrm"] * lat
        return {"nombre": nombre, "ojo": [o.x, o.y, mo["z"] + alto], "mira": [mm["p"].x, mm["p"].y, mm["z"] + 1.0]}
    vistas = [vista("largada", -12, 30)]
    for k, r in enumerate(raudales):
        vistas.append(vista("raudal_%d" % k, r["ci"] - 22, r["ci"] + 6))
    if lomadas:
        vistas.append(vista("lomada", lomadas[0] - 14, lomadas[0] + 10))
    if baches:
        ib, _ = cerca(baches[0][0])
        vistas.append(vista("baches", ib - 12, ib + 6))
    if trans:
        tr = trans[len(trans) // 2]
        vistas.append(vista("esquina", tr["ci"] - 30, tr["ci"], lat=-2.0, alto=2.0))
    if "banco_vista" in especiales:
        vistas.append(especiales["banco_vista"])
    vistas.append({"nombre": "aerea", "ojo": [M[n // 4]["p"].x * 0.2, M[n // 4]["p"].y * 0.2 - 260, 230],
                   "mira": [0, 0, 0]})
    json.dump(vistas, open(os.path.splitext(os.path.abspath(a.blend))[0] + "_vistas.json", "w"), indent=1)
    print("CAOS: " + ", ".join("%s %d" % kv for kv in resumen_caos.items()))
    print("EXTRAS: %d columnas de luz, %d mangos caídos" % (len(columnas) + len(col_trans), len(mangos)))
    return arboles, raudales, objetos_caos + objetos_agua


LLUVIA = """<?xml version="1.0"?>
<!-- KartSuncion: tormenta tropical (mucho más densa que la lluvia original) -->
<particles emitter="box" randomize-initial-y="true">
    <spreading angle="6" />
    <velocity x="-0.004" y="-0.05" z="0.00" />
    <material file="rain.png" clampu="Y" clampv="Y" />
    <rate min="900" max="1300" />
    <lifetime min="6000" max="6000" />
    <size min="1.20" max="1.90" />
    <color min="200 205 215" max="235 240 250" />
</particles>
"""

SALPICADURA = """<?xml version="1.0"?>
<!-- KartSuncion: salpicaduras de barro al cruzar un raudal -->
<particles emitter="box" box_x="0.6" box_y="0.2" box_z="0.6">
    <spreading angle="70" />
    <velocity x="0.000" y="0.006" z="0.000" />
    <material file="water-splash.png" />
    <rate min="60" max="90" decay_rate="40" />
    <lifetime min="450" max="700" />
    <size min="0.30" max="0.55" />
    <color min="150 115 75" max="190 160 120" />
    <gravity strength="0.012" only-force-time="0" />
</particles>
"""


def utf8_track_xml(carpeta):
    """El exportador escribe las tildes como &#243; y el juego no las decodifica (se veía
    "Mariscal L&#243;pez"): se pasan a UTF-8."""
    import re as _re
    ruta = os.path.join(carpeta, "track.xml")
    t = open(ruta, encoding="utf-8").read()
    t = _re.sub(r"&#(\d+);", lambda mm: chr(int(mm.group(1))) if int(mm.group(1)) > 127 else mm.group(0), t)
    open(ruta, "w", encoding="utf-8").write(t)


def exportar(a, arboles, raudales, objetos_caos):
    os.makedirs(os.path.dirname(os.path.abspath(a.blend)), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend))
    carpeta = os.path.join(a.assets, "tracks", a.code)
    os.makedirs(carpeta, exist_ok=True)
    r = bpy.ops.screen.stk_track_export(filepath=os.path.join(carpeta, a.code),
                                         exportScene=True, exportDrivelines=True, exportMaterials=True)
    print("EXPORT:", r, "->", carpeta)
    utf8_track_xml(carpeta)

    # árboles: nodos de biblioteca añadidos a scene.xml (coordenadas STK: x, altura, y)
    ruta = os.path.join(carpeta, "scene.xml")
    xml = open(ruta, encoding="utf-8").read()
    nodos = "".join(
        '  <library name="%s" id="arbol_%d" xyz="%.2f %.2f %.2f" hpr="0.0 %.1f 0.0" scale="%.2f %.2f %.2f">\n  </library>\n'
        % (nm, k, x, z, y, h, s, s, s) for k, (nm, x, y, z, h, s) in enumerate(arboles))
    xml = xml.replace("</scene>", nodos + "".join(objetos_caos) + "</scene>")
    # tormenta dinámica (motor KartSuncion): empieza entre los 35 y los 55 s de carrera
    xml = xml.replace("<weather ", '<weather tormenta-inicio="35" tormenta-azar="20" tormenta-cielo="'
                      'generic_dark_skybox_top.png generic_dark_skybox_bottom.png generic_dark_skybox_east.png '
                      'generic_dark_skybox_west.png generic_dark_skybox_south.png generic_dark_skybox_north.png" ', 1)
    open(ruta, "w", encoding="utf-8").write(xml)

    # sonido del agua: el motor busca los sonidos de materiales en la carpeta de la pista
    import shutil
    shutil.copy(os.path.join(a.assets, "sfx", "waterfall_loop_2.ogg"), carpeta)
    # materiales propios de KartSuncion (el exportador no conoce estos atributos)
    with open(os.path.join(carpeta, "gtasu_salpicadura.xml"), "w", encoding="utf-8") as f:
        f.write(SALPICADURA)
    with open(os.path.join(carpeta, "gtasu_lluvia.xml"), "w", encoding="utf-8") as f:
        f.write(LLUVIA)
    with open(os.path.join(carpeta, "materials.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="utf-8"?>\n<materials>\n')
        f.write('  <material name="gtasu_raudal.png" ignore="Y"/>\n')
        f.write('  <material name="gtasu_raudal_fisica.png" shader="alphatest" raudal-fuerza="%.2f" max-speed="0.55" slowdown-time="0.3">\n'
                '    <particles base="gtasu_salpicadura.xml" condition="drive skid"/>\n'
                '    <sfx filename="waterfall_loop_2.ogg" rolloff="0.3" min_speed="0.5" max_speed="20" '
                'min_pitch="0.8" max_pitch="1.3" positional="Y" volume="1.0"/>\n'
                '  </material>\n' % a.raudal_fuerza)
        # empedrado: más lento que el asfalto (la vibración la da la malla irregular)
        f.write('  <material name="stktex_generic_cobbleStoneA.png" has-gravity="Y" graphical-effect="normal_map" '
                'normal-map="stktex_generic_cobbleStoneA_Normal.png" max-speed="0.82" slowdown-time="0.8">\n'
                '    <sfx filename="gtasu_empedrado.ogg" rolloff="0.4" min_speed="2" max_speed="25" '
                'min_pitch="0.6" max_pitch="1.5" positional="Y" volume="1.0"/>\n'
                '  </material>\n')
        # lomada: hace volar un poco (lomada-salto, motor KartSuncion)
        f.write('  <material name="gtasu_lomada.png" lomada-salto="5.0" golpe-sonido="boing"/>\n')
        f.write('  <material name="gtasu_bache.png" max-speed="0.5" slowdown-time="0.1" golpe-sonido="crash3">\n'
                '    <particles base="smoke_brown.xml" condition="drive skid"/>\n'
                '  </material>\n')
        if a.noche:  # de noche: faroles y carteles de los negocios encendidos (sin sombra)
            f.write('  <material name="gtasu_farol.png" shader="unlit"/>\n')
            for k in range(N_NEGOCIOS):
                f.write('  <material name="gtasu_negocio_%d.png" shader="unlit"/>\n' % k)
        # v1.1: relieve (normal map) de fachadas, paredes y azoteas (texturas_gtasu.py + realce.py)
        for k in range(N_COLORES):
            for base in ("gtasu_fachada_pb_%d" % k, "gtasu_fachada_piso_%d" % k, "gtasu_pared_%d" % k):
                f.write('  <material name="%s.png" normal-map="%s_Normal.png"/>\n' % (base, base))
        f.write('  <material name="gtasu_techo.png" normal-map="gtasu_techo_Normal.png"/>\n')
        f.write('</materials>\n')


if __name__ == "__main__":
    a = args()
    arboles, raudales, objetos_caos = construir(a)
    exportar(a, arboles, raudales, objetos_caos)
