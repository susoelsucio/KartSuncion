"""
KartSuncion - Pista del Mercado 4 "a escala de juguete".

Uso (sin abrir la interfaz de Blender):
  blender -b -noaudio --python blender_mercado.py -- --code asu_mercado4 --name "Mercado 4" \
      --assets RUTA/stk-assets --blend RUTA/salida.blend

No sale de OpenStreetMap: es un circuito inventado, tipo zoco, con muchas curvas.
Los karts quedan del tamaño de un juguete porque todo lo demás es gigante (factor ESC):
pasillos angostos techados con lonas naranjas, azules y verdes y chapas; puestos a los
dos lados cargados de mercadería (ropa, ropa interior, zapatos, juguetes, electrónica,
comida, frutas, yuyos, plásticos, hamacas); cosas colgando del techo; banderines
tricolor; pasillos laterales sin salida; compradores gigantes que cruzan y carretilleros.

Antes hay que generar las texturas con texturas_gtasu.py y texturas_mercado.py
(lo hace 04_generar_mercado.sh).
"""
import argparse, json, math, os, random, shutil, sys
import bpy, bmesh
from mathutils import Vector, kdtree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blender_pista as bp
import caos_urbano as cu
from blender_pista import Materiales, Malla, v3

# ---------------------------------------------------------------- escala de juguete
ESC = 2.8              # todo lo "humano" es 2,8 veces más grande que de verdad
ANCHO_MIN, ANCHO_MAX = 10.0, 11.5  # ancho del pasillo (m): angosto para tanto bulto
FONDO = 2.6            # fondo del mostrador (m)
MOSTRADOR = 1.8        # alto del mostrador (m)
PARED = 8.2            # alto de la pared de mercadería (m)
TECHO_LADO = 9.4       # altura de las lonas sobre las paredes (m)
TECHO_CENTRO = 8.7     # las lonas cuelgan (comba) en el medio del pasillo
TEX_M = 6.0            # metros que cubre una textura de pared
GRILLA = 30.0          # unidad del trazado (m)
COLUMNAS = 8
LOMADA_ALTO, LOMADA_MEDIO = 0.30, 1.4

# trazado (en unidades de GRILLA): un laberinto con curvas, eses y una diagonal
TRAZADO = [(0, 0), (3.5, -0.45), (7, 0), (7, 1.5), (5.5, 1.5), (5.5, 3), (8, 3), (8, 5), (6, 6.5),
           (3, 6.5), (3, 5), (4.5, 5), (4.5, 3.5), (1.5, 3.5), (1.5, 5.5), (0, 5.5),
           (-0.7, 4.1), (0, 2.75), (-0.7, 1.4)]

PAREDES = ["ropa", "interior", "zapatos", "juguetes", "electronica", "comida", "frutas", "yuyos", "plasticos", "hamacas"]
# carteles (texturas_mercado.PUESTOS): índice -> pared
CARTELES = {0: "zapatos", 1: "electronica", 2: "interior", 3: "juguetes", 4: "comida", 5: "frutas", 6: "yuyos",
            7: "plasticos", 8: "ropa", 9: "hamacas", 10: "electronica", 11: "comida", 12: "ropa", 13: "zapatos"}
COLGANTE = {"ropa": "ropa", "interior": "interior", "zapatos": "zapatos", "hamacas": "ropa", "juguetes": "bolsas",
            "plasticos": "bolsas", "electronica": "bolsas"}
LONAS = ["naranja"] * 6 + ["azul"] * 2 + ["verde", "cruda", "chapa", "chapa"]


def args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument("--code", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--assets", required=True)
    ap.add_argument("--blend", required=True)
    ap.add_argument("--vueltas", type=int, default=3)
    ap.add_argument("--semilla", type=int, default=404)
    ap.add_argument("--lomadas", type=int, default=5)
    ap.add_argument("--sin-gente", action="store_true", help="sin compradores ni carretilleros (pruebas)")
    return ap.parse_args(argv)


def doble_faz(malla):
    """El motor dibuja cada cara de un solo lado (no hay materiales de doble faz para los sólidos):
    se agrega una copia invertida de cada cara para que paredes, lonas y carteles se vean de
    los dos lados."""
    bm, uv = malla.bm, malla.uv
    for f in list(bm.faces):
        lps = list(f.loops)[::-1]
        vs = [bm.verts.new(lp.vert.co) for lp in lps]
        nf = bm.faces.new(vs)
        nf.material_index = f.material_index
        for nl, ol in zip(nf.loops, lps):
            nl[uv].uv = ol[uv].uv


def construir(a):
    random.seed(a.semilla)
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    carpeta = os.path.join(a.assets, "tracks", a.code)
    mats = Materiales(a.assets, carpeta)

    # ---- eje del pasillo: esquinas redondeadas y muestras cada metro
    pts = [{"x": x * GRILLA, "y": y * GRILLA, "z": 0.0, "calle": "Mercado 4", "via": "pasillo", "pavimento": "concrete"}
           for x, y in TRAZADO]
    bp.RADIO_ESQUINA = 15.0
    M, total = bp.remuestrear(bp.redondear_esquinas(pts))
    n = len(M)
    # largada a mitad de la primera recta larga
    inicio = int(n * 0.03)
    M = M[inicio:] + M[:inicio]
    tang = [(M[(i + 1) % n]["p"] - M[i - 1]["p"]).normalized() for i in range(n)]
    s = 0.0
    fase = random.uniform(0, 6)
    for i, (m, t) in enumerate(zip(M, tang)):
        m["t"], m["nrm"], m["s"], m["z"] = t, Vector((-t.y, t.x)), s, 0.0
        s += (M[(i + 1) % n]["p"] - m["p"]).length
    # ancho variable (más angosto en algunos tramos), suavizado
    curv = [tang[(i + 3) % n].angle(tang[i - 3]) for i in range(n)]
    ws = []
    for i, m in enumerate(M):
        u = 0.5 + 0.5 * math.sin(m["s"] / 47.0 + fase) * math.sin(m["s"] / 23.0)
        w = ANCHO_MIN + (ANCHO_MAX - ANCHO_MIN) * u
        if curv[i] > math.radians(8):
            w = max(w, 11.0)  # curvas un poco más anchas
        ws.append(w)
    ws = bp.suavizar(ws, 10)
    for m, w in zip(M, ws):
        m["w"] = w

    kd = kdtree.KDTree(n)
    for i, m in enumerate(M):
        kd.insert(v3(m["p"], 0), i)
    kd.balance()

    def dist_idx(i, j):
        d = abs(i - j)
        return min(d, n - d)

    # control: los pasillos no se pisan entre sí
    minimo = 1e9
    for i in range(0, n, 2):
        for (_, j, d) in kd.find_range(v3(M[i]["p"], 0), 2 * (ANCHO_MAX / 2 + FONDO) + 3):
            if dist_idx(i, j) > 45:
                minimo = min(minimo, d)
    print("TRAZADO: %.0f m, %d muestras, separación mínima entre pasillos %.1f m" % (total, n, minimo if minimo < 1e8 else -1))

    # ---- puestos a lo largo de cada costado
    puestos = {1: [], -1: []}  # (s0, s1, pared, cartel o None)
    for lado in (1, -1):
        s0 = random.uniform(0, 4)
        while s0 < total - 4:
            L = random.uniform(6, 11)
            s1 = min(total, s0 + L)
            k = random.choice(list(CARTELES))
            pared = CARTELES[k] if random.random() < 0.75 else random.choice(PAREDES)
            puestos[lado].append((s0, s1, pared, k if (random.random() < 0.6 and pared == CARTELES[k]) else None))
            s0 = s1

    def puesto_en(lado, s_):
        for p in puestos[lado]:
            if p[0] <= s_ < p[1]:
                return p
        return puestos[lado][-1]

    # ---- pasillos laterales sin salida (aberturas en los puestos)
    laterales = []
    SL, SW = 11.0, 6.5
    for _ in range(300):
        if len(laterales) >= 9:
            break
        i = random.randrange(n)
        if dist_idx(i, 0) < 40 or curv[i] > math.radians(3) or any(dist_idx(i, l["ci"]) < 35 for l in laterales):
            continue
        if any(curv[(i + d) % n] > math.radians(3) for d in range(-8, 9, 2)):
            continue
        lado = random.choice((1, -1))
        m = M[i]
        f = m["nrm"] * lado
        c = m["p"] + f * m["w"] / 2
        ok = True
        for al in (0.5, SL / 2, SL, SL + FONDO + 1):
            for pe in (-SW / 2 - FONDO - 1, 0, SW / 2 + FONDO + 1):
                q = c + f * al + m["t"] * pe
                for (_, j, d) in kd.find_range(v3(q, 0), ANCHO_MAX / 2 + FONDO + 1.5):
                    if dist_idx(i, j) > 20:
                        ok = False
        if ok:
            laterales.append({"ci": i, "lado": lado, "f": f, "t": m["t"].copy(), "c": c, "s": m["s"]})

    def en_boca(lado, s_):
        for l in laterales:
            if l["lado"] == lado and abs(s_ - l["s"]) < SW / 2:
                return l
        return None

    # ---- lomadas (mangueras y cables gruesos en el piso, tapados con goma)
    lomadas = []
    for _ in range(300):
        if len(lomadas) >= a.lomadas:
            break
        i = random.randrange(n)
        if dist_idx(i, 0) > 50 and curv[i] < math.radians(2) and all(dist_idx(i, j) > 120 for j in lomadas):
            lomadas.append(i)

    def dz_lomada(i):
        dz = 0.0
        for j in lomadas:
            ds = abs(M[i]["s"] - M[j]["s"]); ds = min(ds, total - ds)
            if ds < LOMADA_MEDIO:
                dz += LOMADA_ALTO * math.cos(math.pi / 2 * ds / LOMADA_MEDIO) ** 2
        return dz

    # ---- piso del pasillo
    malla = Malla(mats)
    filas = []
    for i, m in enumerate(M):
        dz = dz_lomada(i)
        filas.append([malla.v(v3(m["p"] + m["nrm"] * (-m["w"] / 2 + m["w"] * c / COLUMNAS), 0.0 if c in (0, COLUMNAS) else dz))
                      for c in range(COLUMNAS + 1)])
    for i in range(n):
        j = (i + 1) % n
        m = M[i]
        tex = "gtasu_lomada.png" if (dz_lomada(i) > 0.05 and dz_lomada(j) > 0.05) else "gtasu_m_piso.png"
        s0, s1 = m["s"], m["s"] + (M[j]["p"] - m["p"]).length
        for c in range(COLUMNAS):
            l0, l1 = -m["w"] / 2 + m["w"] * c / COLUMNAS, -m["w"] / 2 + m["w"] * (c + 1) / COLUMNAS
            if tex == "gtasu_lomada.png":
                uvs = ((s0 / 2, c / COLUMNAS), (s1 / 2, c / COLUMNAS), (s1 / 2, (c + 1) / COLUMNAS), (s0 / 2, (c + 1) / COLUMNAS))
            else:
                uvs = ((s0 / TEX_M, l0 / TEX_M), (s1 / TEX_M, l0 / TEX_M), (s1 / TEX_M, l1 / TEX_M), (s0 / TEX_M, l1 / TEX_M))
            malla.cara((filas[i][c], filas[j][c], filas[j][c + 1], filas[i][c + 1]), tex, uvs)
    # piso de los pasillos laterales
    for l in laterales:
        q = [l["c"] - l["t"] * SW / 2, l["c"] + l["t"] * SW / 2, l["c"] + l["t"] * SW / 2 + l["f"] * SL,
             l["c"] - l["t"] * SW / 2 + l["f"] * SL]
        if l["lado"] == -1:
            q = q[::-1]
        vs = [malla.v(v3(p, 0.0)) for p in q]
        malla.cara(vs, "gtasu_m_piso.png", [(p.x / TEX_M, p.y / TEX_M) for p in q])
    malla.objeto("piso")

    # ---- suelo de abajo (por si alguien salta los mostradores)
    xs = [m["p"].x for m in M]; ys = [m["p"].y for m in M]
    B = 60.0
    malla = Malla(mats)
    q = [(min(xs) - B, min(ys) - B), (max(xs) + B, min(ys) - B), (max(xs) + B, max(ys) + B), (min(xs) - B, max(ys) + B)]
    malla.cara([malla.v((x, y, -0.05)) for x, y in q], "gtasu_m_piso.png", [(x / TEX_M, y / TEX_M) for x, y in q])
    malla.objeto("suelo")

    # ---- mostradores y paredes de mercadería (a los dos costados)
    malla = Malla(mats)

    def quad(p0, p1, z0a, z0b, z1a, z1b, tex, u0, u1, v0, v1):
        """Cara vertical de p0 a p1 entre alturas z0 (abajo) y z1 (arriba)."""
        vs = [malla.v(v3(p0, z0a)), malla.v(v3(p1, z0b)), malla.v(v3(p1, z1b)), malla.v(v3(p0, z1a))]
        malla.cara(vs, tex, ((u0, v0), (u1, v0), (u1, v1), (u0, v1)))

    mostr = {}
    for lado in (1, -1):
        for i in range(n):
            j = (i + 1) % n
            mi, mj = M[i], M[j]
            s_mid = mi["s"] + 0.5
            if en_boca(lado, s_mid):
                continue
            p = puesto_en(lado, s_mid)
            if p[0] not in mostr:
                mostr[p[0]] = random.randrange(3)
            e0, e1 = mi["p"] + lado * mi["nrm"] * mi["w"] / 2, mj["p"] + lado * mj["nrm"] * mj["w"] / 2
            x0 = mi["p"] + lado * mi["nrm"] * (mi["w"] / 2 + FONDO)
            x1 = mj["p"] + lado * mj["nrm"] * (mj["w"] / 2 + FONDO)
            if lado == 1:  # caras mirando al pasillo
                a0, a1, b0, b1 = e1, e0, x1, x0
                u0, u1 = mj["s"], mi["s"]
            else:
                a0, a1, b0, b1 = e0, e1, x0, x1
                u0, u1 = -mi["s"], -mj["s"]  # textos al derecho (no en espejo) del lado derecho
            tm = "gtasu_m_mostrador_%d.png" % mostr[p[0]]
            quad(a0, a1, 0, 0, MOSTRADOR, MOSTRADOR, tm, u0 / 5.0, u1 / 5.0, 0, MOSTRADOR / 2.5)
            # tapa del mostrador (mercadería vista de arriba)
            vs = [malla.v(v3(a0, MOSTRADOR)), malla.v(v3(a1, MOSTRADOR)), malla.v(v3(b1, MOSTRADOR)), malla.v(v3(b0, MOSTRADOR))]
            tp = "gtasu_m_pared_%s.png" % p[2]
            malla.cara(vs, tp, ((u0 / TEX_M, 0), (u1 / TEX_M, 0), (u1 / TEX_M, FONDO / TEX_M), (u0 / TEX_M, FONDO / TEX_M)))
            # pared de mercadería detrás del mostrador
            quad(b0, b1, MOSTRADOR, MOSTRADOR, PARED, PARED, tp, u0 / TEX_M, u1 / TEX_M, 0, (PARED - MOSTRADOR) / TEX_M)
            # franja de lona entre la pared y el techo
            quad(b0, b1, PARED, PARED, TECHO_LADO, TECHO_LADO, "gtasu_m_lona_cruda.png", u0 / 4, u1 / 4, 0, 0.3)
    # tapas de los costados en las bocas de los pasillos laterales + pasillos laterales
    for l in laterales:
        f, t, c = l["f"], l["t"], l["c"]
        for sg in (-1, 1):
            e = c + t * sg * SW / 2
            x = e + f * FONDO
            pa, pb = (e, x) if (sg * l["lado"]) < 0 else (x, e)
            quad(pa, pb, 0, 0, MOSTRADOR, MOSTRADOR, "gtasu_m_madera.png", 0, FONDO / 4, 0, MOSTRADOR / 4)
            quad(pa, pb, MOSTRADOR, MOSTRADOR, PARED, PARED, "gtasu_m_madera.png", 0, FONDO / 4, 0, (PARED - MOSTRADOR) / 4)
            # mostradores a lo largo del lateral (de la boca al fondo)
            pared = random.choice(PAREDES)
            a_ = c + t * sg * SW / 2 + f * FONDO
            b_ = c + t * sg * SW / 2 + f * SL
            ax, bx = a_ + t * sg * FONDO, b_ + t * sg * FONDO
            if (sg * l["lado"]) < 0:
                a_, b_, ax, bx = b_, a_, bx, ax
            Lm = (b_ - a_).length
            quad(a_, b_, 0, 0, MOSTRADOR, MOSTRADOR, "gtasu_m_mostrador_%d.png" % random.randrange(3), 0, Lm / 5, 0, MOSTRADOR / 2.5)
            quad(ax, bx, MOSTRADOR, MOSTRADOR, PARED, PARED, "gtasu_m_pared_%s.png" % pared, 0, Lm / TEX_M, 0, (PARED - MOSTRADOR) / TEX_M)
            vs = [malla.v(v3(a_, MOSTRADOR)), malla.v(v3(b_, MOSTRADOR)), malla.v(v3(bx, MOSTRADOR)), malla.v(v3(ax, MOSTRADOR))]
            malla.cara(vs, "gtasu_m_pared_%s.png" % pared, ((0, 0), (Lm / TEX_M, 0), (Lm / TEX_M, FONDO / TEX_M), (0, FONDO / TEX_M)))
        # fondo del lateral: pared de mercadería
        e0 = c + f * SL - t * (SW / 2 + FONDO); e1 = c + f * SL + t * (SW / 2 + FONDO)
        if l["lado"] == -1:
            e0, e1 = e1, e0
        quad(e0, e1, 0, 0, PARED, PARED, "gtasu_m_pared_%s.png" % random.choice(PAREDES), 0, (SW + 2 * FONDO) / TEX_M, 0, PARED / TEX_M)

    # ---- cajones, bolsas y cajas que invaden el pasillo (obstáculos)
    bultos = 0
    for lado in (1, -1):
        s_ = random.uniform(8, 20)
        while s_ < total - 10:
            i = int(s_) % n
            m = M[i]
            if (dist_idx(i, 0) > 25 and not en_boca(lado, s_) and all(dist_idx(i, j) > 10 for j in lomadas)
                    and all(curv[(i + d) % n] < math.radians(2.5) for d in range(-6, 7, 2))):
                largo = random.uniform(1.6, 3.2)
                sale = random.uniform(0.35, 0.8)
                alto = random.choice((1.1, 1.6, 2.2))
                base = m["p"] + lado * m["nrm"] * (m["w"] / 2 - sale / 2 + 0.05)
                cs = [base + m["t"] * dx * largo / 2 + lado * m["nrm"] * dy * sale / 2
                      for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                if lado == 1:
                    cs = cs[::-1]
                tm = "gtasu_m_mostrador_%d.png" % random.randrange(3)
                vb = [malla.v(v3(c_, 0)) for c_ in cs]; vt = [malla.v(v3(c_, alto)) for c_ in cs]
                for k in range(4):
                    Lk = (cs[(k + 1) % 4] - cs[k]).length
                    malla.cara((vb[k], vb[(k + 1) % 4], vt[(k + 1) % 4], vt[k]), tm, ((0, 0), (Lk / 5, 0), (Lk / 5, alto / 2.5), (0, alto / 2.5)))
                malla.cara(vt, tm, ((0, 0.5), (0.3, 0.5), (0.3, 0.8), (0, 0.8)))
                bultos += 1
            s_ += random.uniform(14, 26)
    doble_faz(malla)
    malla.objeto("puestos", normales=False)

    # ---- techo: lonas y chapas, con comba, en paños de distintos colores
    malla = Malla(mats)
    panos, s_ = [], 0.0
    while s_ < total:
        L = random.uniform(4, 9)
        panos.append((s_, min(total, s_ + L), random.choice(LONAS) if random.random() > 0.04 else None))
        s_ += L

    def pano_en(s_):
        for p in panos:
            if p[0] <= s_ < p[1]:
                return p
        return panos[-1]
    for i in range(n):
        j = (i + 1) % n
        p = pano_en(M[i]["s"] + 0.5)
        if p[2] is None:
            continue  # hueco en el techo: entra la luz
        tex = "gtasu_m_chapa.png" if p[2] == "chapa" else "gtasu_m_lona_%s.png" % p[2]
        mi, mj = M[i], M[j]
        cols = []
        for m in (mi, mj):
            hw = m["w"] / 2 + FONDO
            fila = []
            for k in range(5):
                u = -1 + 2 * k / 4
                z = TECHO_LADO - (TECHO_LADO - TECHO_CENTRO) * (1 - u * u) if p[2] != "chapa" else TECHO_LADO + 0.2
                fila.append((m["p"] + m["nrm"] * hw * u, z))
            cols.append(fila)
        for k in range(4):
            (a0, za0), (a1, za1) = cols[0][k], cols[0][k + 1]
            (b0, zb0), (b1, zb1) = cols[1][k], cols[1][k + 1]
            vs = [malla.v(v3(a0, za0)), malla.v(v3(b0, zb0)), malla.v(v3(b1, zb1)), malla.v(v3(a1, za1))]
            malla.cara(vs, tex, ((mi["s"] / 4, k / 4), (mj["s"] / 4, k / 4), (mj["s"] / 4, (k + 1) / 4), (mi["s"] / 4, (k + 1) / 4)))
    for l in laterales:  # techo de los laterales
        f, t, c = l["f"], l["t"], l["c"]
        q = [c - t * (SW / 2 + FONDO), c + t * (SW / 2 + FONDO), c + t * (SW / 2 + FONDO) + f * (SL + 0.5),
             c - t * (SW / 2 + FONDO) + f * (SL + 0.5)]
        vs = [malla.v(v3(p_, TECHO_LADO + 0.1)) for p_ in q]
        malla.cara(vs, "gtasu_m_lona_%s.png" % random.choice(["naranja", "azul", "verde"]), ((0, 0), (2, 0), (2, 3), (0, 3)))
    doble_faz(malla)
    malla.objeto("techo")

    # ---- colgantes (sin colisión): ropa, ropa interior, zapatillas, bolsas, banderines, focos, cables
    mc = Malla(mats)

    def tira(p0, p1, z_arriba, alto, tex, u1=1.0):
        vs = [mc.v(v3(p0, z_arriba - alto)), mc.v(v3(p1, z_arriba - alto)), mc.v(v3(p1, z_arriba)), mc.v(v3(p0, z_arriba))]
        mc.cara(vs, tex, ((0, 0), (u1, 0), (u1, 1), (0, 1)))

    colgados = 0
    for lado in (1, -1):
        for (s0, s1, pared, _) in puestos[lado]:
            if pared not in COLGANTE or random.random() < 0.25 or en_boca(lado, (s0 + s1) / 2):
                continue
            i0, i1 = int(s0 + 0.5) % n, int(s1 - 0.5) % n
            if dist_idx(i0, i1) < 3:
                continue
            tex = "gtasu_m_colg_%s.png" % COLGANTE[pared]
            alto = 1.75 if COLGANTE[pared] == "interior" else 3.4
            lat = random.uniform(0.2, 0.9)
            pa = M[i0]["p"] + lado * M[i0]["nrm"] * (M[i0]["w"] / 2 - lat)
            pb = M[i1]["p"] + lado * M[i1]["nrm"] * (M[i1]["w"] / 2 - lat)
            tira(pa, pb, TECHO_LADO - 0.9, alto, tex, (pb - pa).length / 7.0)
            colgados += 1
    # banderines tricolor y focos cruzando el pasillo
    s_ = 6.0
    while s_ < total:
        i = int(s_) % n
        m = M[i]
        hw = m["w"] / 2 + 0.5
        pa, pb = m["p"] + m["nrm"] * hw, m["p"] - m["nrm"] * hw
        mid = (pa + pb) / 2 + m["t"] * random.uniform(-2, 2)
        for (x0, x1) in ((pa, mid), (mid, pb)):
            tira(x0, x1, TECHO_CENTRO - 0.35, 0.7, "gtasu_m_banderines.png", (x1 - x0).length / 3.5)
        # foco colgando del cable (dos cuadrados en cruz)
        fc = m["p"] + m["t"] * 2.5
        for d in (m["t"], m["nrm"]):
            tira(fc - d * 0.35, fc + d * 0.35, TECHO_CENTRO - 0.9, 0.7, "gtasu_m_foco.png")
        s_ += random.uniform(16, 26)
    # maraña de cables (700 medidores de luz...)
    negro = cu.uv_celda(37)

    def cable(a3, b3, sag, g=0.03):
        pts_ = []
        for k in range(9):
            u = k / 8
            q = a3.lerp(b3, u); q.z -= sag * 4 * u * (1 - u); pts_.append(q)
        for k in range(8):
            p0, p1 = pts_[k], pts_[k + 1]
            d = p1 - p0
            lat = Vector((-d.y, d.x, 0))
            lat = lat.normalized() * g if lat.length > 1e-6 else Vector((g, 0, 0))
            for off in (lat, Vector((0, 0, g))):
                mc.cara([mc.v(p0 - off), mc.v(p1 - off), mc.v(p1 + off), mc.v(p0 + off)], "gtasu_paleta.png", (negro,) * 4)
    for i in range(0, n, 7):
        m = M[i]
        for _ in range(random.randint(1, 3)):
            j = (i + random.randint(-6, 6)) % n
            mj = M[j]
            a3 = v3(m["p"] + m["nrm"] * (m["w"] / 2 + FONDO * 0.9), PARED + random.uniform(0.0, 0.9))
            b3 = v3(mj["p"] - mj["nrm"] * (mj["w"] / 2 + FONDO * 0.9), PARED + random.uniform(0.0, 0.9))
            cable(a3, b3, random.uniform(0.3, 1.2), random.choice((0.025, 0.04)))
    doble_faz(mc)
    ob_c = mc.objeto("gtasu_m_colgantes")
    for o in bpy.context.scene.objects:
        o.select_set(False)
    ob_c.select_set(True)
    bpy.context.view_layer.objects.active = ob_c
    bpy.ops.screen.spm_export(localsp=False, filepath=os.path.join(carpeta, "gtasu_m_colgantes.spm"),
                              selection_type="selected", export_tangent=False)
    ob_c["type"] = "ignore"

    # ---- carteles de los puestos y arco de entrada (con colisión no hace falta: van altos)
    malla = Malla(mats)
    carteles = 0
    for lado in (1, -1):
        for (s0, s1, pared, k) in puestos[lado]:
            if k is None or s1 - s0 < 5 or en_boca(lado, (s0 + s1) / 2):
                continue
            i = int((s0 + s1) / 2) % n
            m = M[i]
            ancho = min(5.6, s1 - s0 - 0.6)
            c = m["p"] + lado * m["nrm"] * (m["w"] / 2 + FONDO - 0.15)
            t = m["t"] * lado  # (con -lado los carteles se leían en espejo)
            pa, pb = c - t * ancho / 2, c + t * ancho / 2
            zc = PARED - 0.9
            vs = [malla.v(v3(pa, zc - ancho / 8)), malla.v(v3(pb, zc - ancho / 8)), malla.v(v3(pb, zc + ancho / 8)), malla.v(v3(pa, zc + ancho / 8))]
            malla.cara(vs, "gtasu_m_cartel_%d.png" % k, ((0, 0), (1, 0), (1, 1), (0, 1)))
            carteles += 1
    # arco "MERCADO 4" sobre la largada, mirando a los que llegan
    m = M[int(6) % n]
    hw = m["w"] / 2 + FONDO
    pa, pb = m["p"] + m["nrm"] * hw, m["p"] - m["nrm"] * hw
    vs = [malla.v(v3(pb, 5.6)), malla.v(v3(pa, 5.6)), malla.v(v3(pa, 5.6 + 2 * hw / 4)), malla.v(v3(pb, 5.6 + 2 * hw / 4))]
    malla.cara(vs, "gtasu_m_arco.png", ((1, 0), (0, 0), (0, 1), (1, 1)))
    for p_ in (pa, pb):  # columnas del arco (dentro de los mostradores)
        q = p_ - (p_ - m["p"]).normalized() * 0.6
        cs = [q + Vector((dx, dy)) * 0.3 for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        vb = [malla.v(v3(c_, 0)) for c_ in cs]; vt = [malla.v(v3(c_, 5.6 + 2 * hw / 4)) for c_ in cs]
        for k in range(4):
            malla.cara((vb[k], vb[(k + 1) % 4], vt[(k + 1) % 4], vt[k]), "gtasu_m_madera.png", ((0, 0), (0.2, 0), (0.2, 2), (0, 2)))
    doble_faz(malla)
    malla.objeto("carteles")

    # ---- mercadería gigante sobre los mostradores (decoración sin colisión)
    for f_ in ("gtasu_mango", "gtasu_chipa", "gtasu_terere_grande"):
        shutil.copy(os.path.join(a.assets, "models", f_ + ".spm"), carpeta)
    for tx in ("gtasu_mango.png", "gtasu_chipa.png", "gtasu_mimbre.png", "gtasu_repasador.png", "gtasu_guampa.png",
               "gtasu_yerba.png", "gtasu_metal.png"):
        shutil.copy(os.path.join(a.assets, "models", tx), carpeta)
    objetos = []
    deco = {"frutas": ("gtasu_mango.spm", 1.6, 4), "comida": ("gtasu_chipa.spm", 1.9, 1), "yuyos": ("gtasu_terere_grande.spm", 2.2, 2)}
    for lado in (1, -1):
        for (s0, s1, pared, _) in puestos[lado]:
            if pared not in deco or en_boca(lado, (s0 + s1) / 2):
                continue
            mod, esc, cant = deco[pared]
            for k in range(cant):
                s_ = s0 + (s1 - s0) * (k + 0.5) / cant + random.uniform(-0.5, 0.5)
                i = int(s_) % n
                m = M[i]
                p_ = m["p"] + lado * m["nrm"] * (m["w"] / 2 + random.uniform(0.6, FONDO - 0.6))
                e = esc * random.uniform(0.85, 1.15)
                objetos.append('  <object id="deco_%d" type="animation" xyz="%.2f %.2f %.2f" hpr="%.1f %.1f %.1f" '
                               'scale="%.2f %.2f %.2f" interaction="ghost" model="%s" skeletal-animation="false">\n  </object>\n'
                               % (len(objetos), p_.x, MOSTRADOR - (0.6 * e if mod == "gtasu_mango.spm" else 0), p_.y,
                                  random.uniform(-20, 20) if mod == "gtasu_mango.spm" else 0, random.uniform(0, 360),
                                  random.uniform(-20, 20) if mod == "gtasu_mango.spm" else 0, e, e, e, mod))
    objetos.append('  <object id="gtasu_m_colgantes" type="animation" xyz="0.00 0.00 0.00" hpr="0.0 0.0 0.0" '
                   'scale="1.00 1.00 1.00" interaction="ghost" model="gtasu_m_colgantes.spm" skeletal-animation="false">\n  </object>\n')

    # ---- compradores gigantes que cruzan y carretilleros
    modelos_p = []
    for k in range(6):
        mp = cu.peaton(random.choice(cu.ROPA), random.choice(cu.ROPA), random.choice(cu.PIEL), random.choice(cu.PELO))
        if k % 2:  # bolsas de compras en las manos
            for y in (-0.36, 0.36):
                mp.caja((0.05, y, 0.75), (0.22, 0.08, 0.3), random.choice(cu.ROPA))
        for v in mp.bm.verts:
            v.co *= ESC
        modelos_p.append(mp.exportar("gtasu_m_comprador_%d" % k, carpeta, mats))
    modelos_c = []
    for k in range(2):
        mp = cu.peaton(random.choice(cu.ROPA), random.choice(cu.ROPA), random.choice(cu.PIEL), random.choice(cu.PELO))
        mp.caja((0.95, 0, 0.55), (1.1, 0.7, 0.08), 23)                      # carretilla
        mp.caja((1.4, 0, 0.25), (0.25, 0.08, 0.5), 32)                      # rueda
        mp.caja((0.35, 0, 0.75), (0.5, 0.06, 0.06), 36)                     # manijas
        for b in range(4):
            mp.caja((0.75 + 0.25 * (b % 2), -0.15 + 0.3 * (b // 2), 0.75 + 0.1 * b), (0.4, 0.3, 0.3), random.choice([1, 6, 12, 26]))
        for v in mp.bm.verts:
            v.co *= ESC
        modelos_c.append(mp.exportar("gtasu_m_carretilla_%d" % k, carpeta, mats))
    compradores = 0
    usados = []
    for l in ([] if a.sin_gente else laterales):  # salen de los pasillos laterales y cruzan
        if compradores >= 6:
            break
        m = M[l["ci"]]
        a_ = l["c"] + l["f"] * 4.0
        b_ = m["p"] - l["f"] * (m["w"] / 2 - 1.2)
        objetos.append(cu.objeto_xml("comprador_%d" % compradores, random.choice(modelos_p),
                                     cu.ida_y_vuelta(a_, b_, 0, 0, random.uniform(1.6, 2.4), random.uniform(1, 5), random.uniform(1, 4))))
        usados.append(l["ci"]); compradores += 1
    for _ in range(200):
        if compradores >= 11 or a.sin_gente:
            break
        i = random.randrange(n)
        if dist_idx(i, 0) < 40 or any(dist_idx(i, u) < 50 for u in usados) or any(dist_idx(i, j) < 15 for j in lomadas):
            continue
        m = M[i]
        a_, b_ = m["p"] + m["nrm"] * (m["w"] / 2 - 1.0), m["p"] - m["nrm"] * (m["w"] / 2 - 1.0)
        objetos.append(cu.objeto_xml("comprador_%d" % compradores, random.choice(modelos_p),
                                     cu.ida_y_vuelta(a_, b_, 0, 0, random.uniform(1.4, 2.2), random.uniform(2, 7), random.uniform(2, 7))))
        usados.append(i); compradores += 1
    carretillas = 0
    for _ in range(200):
        if carretillas >= 3 or a.sin_gente:
            break
        i = random.randrange(n)
        j = (i + 30) % n
        if dist_idx(i, 0) < 60 or any(dist_idx(i, u) < 40 or dist_idx(j, u) < 40 for u in usados):
            continue
        if any(curv[(i + d) % n] > math.radians(3) for d in range(0, 31, 3)):
            continue
        lado = random.choice((1, -1))
        mi, mj = M[i], M[j]
        a_ = mi["p"] + lado * mi["nrm"] * (mi["w"] / 2 - 1.6)
        b_ = mj["p"] + lado * mj["nrm"] * (mj["w"] / 2 - 1.6)
        objetos.append(cu.objeto_xml("carretilla_%d" % carretillas, random.choice(modelos_c),
                                     cu.ida_y_vuelta(a_, b_, 0, 0, 2.2, 3, 3)))
        usados.append(i); carretillas += 1

    # ---- driveline (más angosta donde hay bultos: la IA se mantiene al centro)
    bm = bmesh.new()
    idxs = list(range(0, n, 5))
    if n - idxs[-1] < 3:
        idxs.pop()
    anchos = [[M[i]["w"] / 2 - 1.4, M[i]["w"] / 2 - 1.4] for i in idxs]

    def pos(k, lado):
        m = M[idxs[k % len(idxs)]]
        return m["p"] + m["nrm"] * (anchos[k % len(idxs)][0] if lado > 0 else -anchos[k % len(idxs)][1])

    def cruz(o, a_, b_):
        return (a_.x - o.x) * (b_.y - o.y) - (a_.y - o.y) * (b_.x - o.x)
    arreglados = 0
    for _ in range(25):
        malos = 0
        for k in range(len(idxs)):
            R0, R1, L1, L0 = pos(k, -1), pos(k + 1, -1), pos(k + 1, 1), pos(k, 1)
            if min(cruz(R0, R1, L1), cruz(R0, L1, L0), cruz(R1, L1, L0), cruz(R1, L0, R0)) <= 0:
                malos += 1
                for kk in (k, k + 1):
                    a_ = anchos[kk % len(idxs)]
                    a_[0] = max(1.5, a_[0] * 0.85); a_[1] = max(1.5, a_[1] * 0.85)
        if not malos:
            break
        arreglados += malos
    lv, rv = [], []
    for k, i in enumerate(idxs):
        m = M[i]
        lv.append(bm.verts.new(v3(m["p"] + m["nrm"] * anchos[k][0], 0.1)))
        rv.append(bm.verts.new(v3(m["p"] - m["nrm"] * anchos[k][1], 0.1)))
    for k in range(len(idxs)):
        bm.edges.new((lv[k], rv[k]))
        if k:
            bm.edges.new((lv[k - 1], lv[k])); bm.edges.new((rv[k - 1], rv[k]))
    m = M[0]; hw = m["w"] / 2 - 0.5; atras = -m["t"] * 1.5
    al = bm.verts.new(v3(m["p"] + atras + m["nrm"] * hw, 0.1))
    ar = bm.verts.new(v3(m["p"] + atras - m["nrm"] * hw, 0.1))
    bm.edges.new((al, lv[0])); bm.edges.new((ar, rv[0]))
    me = bpy.data.meshes.new("driveline_principal"); bm.to_mesh(me); bm.free()
    dl = bpy.data.objects.new("driveline_principal", me)
    bpy.context.scene.collection.objects.link(dl)
    dl["type"] = "main-driveline"; dl["activate"] = "check1"; dl.display_type = "WIRE"
    print("DRIVELINE: %d quads, %d correcciones de pliegues" % (len(idxs), arreglados))

    m = M[n // 2]; hw = m["w"] / 2 + FONDO
    bm = bmesh.new()
    c1 = bm.verts.new(v3(m["p"] + m["nrm"] * hw, 0)); c2 = bm.verts.new(v3(m["p"] - m["nrm"] * hw, 0))
    bm.edges.new((c1, c2))
    me = bpy.data.meshes.new("check1"); bm.to_mesh(me); bm.free()
    ck = bpy.data.objects.new("check1", me)
    bpy.context.scene.collection.objects.link(ck)
    ck["type"] = "check"; ck["name"] = "check1"; ck["activate"] = "lap"; ck.display_type = "WIRE"

    # ---- ítems: cajas cada ~70 m, tereré intercalado, chipa frente a las chiperías, mangos frente a las fruterías
    def en_curva(i, margen=14):
        return any(curv[(i + d) % n] > math.radians(2.5) for d in range(-margen, margen + 1, 2))

    def empty(nombre, p, tipo):
        e = bpy.data.objects.new(nombre, None)
        e.location = p; e["type"] = tipo
        bpy.context.scene.collection.objects.link(e)
    filas_items, s_ = 0, 45.0
    while s_ < total - 25:
        i = int(s_) % n
        if all(dist_idx(i, j) > 8 for j in lomadas):
            m = M[i]
            # en las curvas, cajas y turbos al centro (si no, los vehículos largos se encajan contra los puestos)
            for off in ((0.0,) if en_curva(i, 6) else (-0.28, 0.0, 0.28)):
                empty("item_%d_%+.1f" % (filas_items, off), v3(m["p"] + m["nrm"] * m["w"] * off, 0.6), "item")
            mm = M[(i + 18) % n]
            lat_n = 0.0 if en_curva((i + 18) % n, 6) else random.choice((-0.2, 0.2))
            empty("nitro_%d" % filas_items, v3(mm["p"] + mm["nrm"] * mm["w"] * lat_n, 0.6),
                  "nitro_big" if filas_items % 3 == 2 else "nitro_small")
            filas_items += 1
            s_ += 70.0
        else:
            s_ += 5.0
    mangos = 0
    for lado in (1, -1):
        for (s0, s1, pared, _) in puestos[lado]:
            if pared == "frutas" and not en_boca(lado, (s0 + s1) / 2) and (s0 > 30):
                for _ in range(random.randint(1, 2)):
                    i = int(random.uniform(s0, s1)) % n
                    if en_curva(i, 8):
                        continue  # en las curvas, los vehículos largos se encajan al esquivarlos
                    m = M[i]
                    empty("mango_%d" % mangos, v3(m["p"] + lado * m["nrm"] * (m["w"] / 2 - random.uniform(1.0, 2.5)), 0.3), "banana")
                    mangos += 1

    # ---- sol (bajo techo: mucha luz ambiente cálida, como la que filtran las lonas)
    sol_d = bpy.data.lights.new("sol", "SUN")
    sol = bpy.data.objects.new("sol", sol_d)
    sol.location = (M[0]["p"].x + 200, M[0]["p"].y + 150, 300)
    sol["type"] = "sun"; sol["ambient"] = "175 160 140"; sol["diffuse"] = "230 210 175"; sol["specular"] = "200 200 200"
    bpy.context.scene.collection.objects.link(sol)

    sc = bpy.context.scene
    props = {
        "is_stk_track": "true", "code": a.code, "name": a.name, "designer": "KartSuncion",
        "groups": "KartSuncion", "music": "West.music", "default_num_laps": a.vueltas,
        "track_version": 7, "arena": "false", "soccer": "false", "cutscene": "false",
        "sky_type": "box",
        "sky_texture1": "generic_lightblue_skybox_north.png", "sky_texture2": "generic_lightblue_skybox_top.png",
        "sky_texture3": "generic_lightblue_skybox_bottom.png", "sky_texture4": "generic_lightblue_skybox_east.png",
        "sky_texture5": "generic_lightblue_skybox_west.png", "sky_texture6": "generic_lightblue_skybox_south.png",
        "camera_far": "600", "description": "Mercado 4 a escala de juguete (circuito inventado)",
        "screenshot": "screenshot.jpg",
    }
    for k, v in props.items():
        sc[k] = v

    def vista(nombre, i_ojo, i_mira, lat=0.0, alto=2.2):
        mo, mm = M[i_ojo % n], M[i_mira % n]
        o = mo["p"] + mo["nrm"] * lat
        return {"nombre": nombre, "ojo": [o.x, o.y, alto], "mira": [mm["p"].x, mm["p"].y, 1.6]}
    vistas = [vista("largada", -10, 30)]
    if laterales:
        vistas.append(vista("lateral", laterales[0]["ci"] - 20, laterales[0]["ci"] + 4, lat=-1.5))
    k_c = max(range(n), key=lambda i: curv[i])
    vistas.append(vista("curva", k_c - 25, k_c + 5))
    if lomadas:
        vistas.append(vista("lomada", lomadas[0] - 14, lomadas[0] + 10))
    vistas.append({"nombre": "aerea", "ojo": [0, min(ys) - 220, 260], "mira": [(min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, 0]})
    json.dump(vistas, open(os.path.splitext(os.path.abspath(a.blend))[0] + "_vistas.json", "w"), indent=1)
    print("PISTA: %.0f m, %d puestos, %d pasillos laterales, %d bultos, %d carteles, %d colgados, %d lomadas, "
          "%d filas de ítems, %d mangos" % (total, len(puestos[1]) + len(puestos[-1]), len(laterales), bultos, carteles,
                                            colgados, len(lomadas), filas_items, mangos))
    print("CAOS: %d compradores gigantes, %d carretilleros" % (compradores, carretillas))
    return objetos


MATERIALES = """<?xml version="1.0" encoding="utf-8"?>
<materials>
  <material name="gtasu_lomada.png" lomada-salto="5.0" golpe-sonido="boing"/>
  <material name="gtasu_m_lona_naranja.png" backface-culling="N"/>
  <material name="gtasu_m_lona_azul.png" backface-culling="N"/>
  <material name="gtasu_m_lona_verde.png" backface-culling="N"/>
  <material name="gtasu_m_lona_cruda.png" backface-culling="N"/>
  <material name="gtasu_m_chapa.png" backface-culling="N"/>
  <material name="gtasu_m_arco.png" backface-culling="N"/>
  <material name="gtasu_m_colg_ropa.png" shader="alphatest" backface-culling="N"/>
  <material name="gtasu_m_colg_interior.png" shader="alphatest" backface-culling="N"/>
  <material name="gtasu_m_colg_zapatos.png" shader="alphatest" backface-culling="N"/>
  <material name="gtasu_m_colg_bolsas.png" shader="alphatest" backface-culling="N"/>
  <material name="gtasu_m_banderines.png" shader="alphatest" backface-culling="N"/>
  <material name="gtasu_m_foco.png" shader="additive" backface-culling="N"/>
</materials>
"""


def exportar(a, objetos):
    os.makedirs(os.path.dirname(os.path.abspath(a.blend)), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.blend))
    carpeta = os.path.join(a.assets, "tracks", a.code)
    r = bpy.ops.screen.stk_track_export(filepath=os.path.join(carpeta, a.code),
                                         exportScene=True, exportDrivelines=True, exportMaterials=True)
    print("EXPORT:", r, "->", carpeta)
    bp.utf8_track_xml(carpeta)
    ruta = os.path.join(carpeta, "scene.xml")
    xml = open(ruta, encoding="utf-8").read()
    xml = xml.replace("</scene>", "".join(objetos) + "</scene>")
    open(ruta, "w", encoding="utf-8").write(xml)
    # el resto de las texturas del mercado, visibles de los dos lados (paredes y carteles finos)
    extra = "".join('  <material name="%s" backface-culling="N"/>\n' % f for f in sorted(os.listdir(carpeta))
                    if f.startswith("gtasu_m_") and f.endswith(".png") and ('"%s"' % f) not in MATERIALES)
    open(os.path.join(carpeta, "materials.xml"), "w", encoding="utf-8").write(MATERIALES.replace("</materials>", extra + "</materials>"))


if __name__ == "__main__":
    a = args()
    objetos = construir(a)
    exportar(a, objetos)
