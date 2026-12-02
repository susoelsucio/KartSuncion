"""
KartSuncion - Modelos de los ítems propios (reemplazan a los del juego original).

Uso: blender -b -noaudio --python modelos_items.py -- RUTA/stk-assets/models

  banana     -> gtasu_mango.spm         (mango verde y rojo, del tamaño de la banana)
  nitro-big  -> gtasu_chipa.spm          (chipa gigante en forma de rosquilla: el turbo grande)
  nitro-small-> gtasu_terere_chico.spm   (guampa de tereré con bombilla: el turbo chico)
  bubblegum  -> gtasu_barrera_pmt.spm   (barrera de tránsito que se deja detrás)

stk-code/data/items.xml apunta a estos modelos.
"""
import bpy, bmesh, math, os, sys
from PIL import Image, ImageDraw, ImageFont

ARGS = sys.argv[sys.argv.index("--") + 1:]
DEST = ARGS[0]
PREVIEW = ARGS[ARGS.index("--preview") + 1] if "--preview" in ARGS else None
_pos = [0.0]
FUENTE = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"


def guardar(img, nombre):
    ruta = os.path.join(DEST, nombre); img.save(ruta); return ruta


def material(nombre, ruta):
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    tn = m.node_tree.nodes.new("ShaderNodeTexImage"); tn.image = bpy.data.images.load(ruta)
    m.node_tree.links.new(tn.outputs["Color"], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    return m


def exportar(bm, mats, archivo):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(archivo); bm.to_mesh(me); bm.free()
    for m in mats:
        me.materials.append(m)
    ob = bpy.data.objects.new(archivo, me); bpy.context.scene.collection.objects.link(ob)
    for o in bpy.context.scene.objects:
        o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.screen.spm_export(localsp=True, filepath=os.path.join(DEST, archivo),
                              selection_type="selected", export_tangent=False)
    if PREVIEW:
        ob.location.x = _pos[0]; _pos[0] += 2.6
    else:
        bpy.data.objects.remove(ob, do_unlink=True)
    print("MODELO", archivo)


def uv_caja(bm, uv, cara, rect):
    (u0, v0, u1, v1) = rect
    for lp, c in zip(cara.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))):
        lp[uv].uv = c


for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)

# ------------------------------------------------------------------ mango
W = 256
img = Image.new("RGB", (W, W))
px = img.load()
for y in range(W):
    for x in range(W):
        u, v = x / W, y / W
        rojo = min(1.0, max(0.0, 0.45 + 0.9 * math.cos(2 * math.pi * (u - 0.25))))  # chapa roja amplia
        rojo *= min(1.0, max(0.0, 1.25 - abs(v - 0.5) * 2.2))
        verde = (70, 150, 45); amarillo = (225, 190, 50); rojo_c = (200, 35, 40)
        base = tuple(int(verde[k] * (1 - 0.35 * v) + amarillo[k] * 0.35 * v) for k in range(3))
        c = tuple(int(base[k] * (1 - rojo) + rojo_c[k] * rojo) for k in range(3))
        px[x, y] = c
d = ImageDraw.Draw(img)
for k in range(140):  # pintitas (lenticelas)
    x, y = (k * 97) % W, (k * 53) % W
    d.ellipse([x, y, x + 2, y + 2], fill=(235, 220, 140))
m_mango = material("gtasu_mango", guardar(img, "gtasu_mango.png"))
bm = bmesh.new()
bm.loops.layers.uv.new()  # sin capa UV, calc_uvs no hace nada
bmesh.ops.create_uvsphere(bm, u_segments=18, v_segments=12, radius=0.5, calc_uvs=True)
for v in bm.verts:  # forma de mango: alargado, panzón y con la punta curvada
    x, y, z = v.co
    v.co.x = x * 1.0; v.co.y = y * 1.9; v.co.z = z * 1.1
    v.co.x += 0.18 * (v.co.y / 0.95) ** 2   # curvatura
    v.co.z += 0.6
exportar(bm, [m_mango], "gtasu_mango.spm")

# ------------------------------------------------------------------ guampa de tereré
img = Image.new("RGB", (256, 256), (120, 70, 35))  # cuero
d = ImageDraw.Draw(img)
for y in (40, 210):  # costuras
    for x in range(0, 256, 12):
        d.line([(x, y), (x + 6, y)], fill=(230, 210, 170), width=3)
d.rectangle([0, 0, 255, 18], fill=(190, 160, 60))      # aro de alpaca (arriba)
d.rectangle([0, 238, 255, 255], fill=(190, 160, 60))   # aro (abajo)
d.text((70, 95), "PY", font=ImageFont.truetype(FUENTE, 60), fill=(200, 30, 35))
d.rectangle([0, 0, 0, 0], fill=(0, 0, 0))
ruta_guampa = guardar(img, "gtasu_guampa.png")
img = Image.new("RGB", (64, 64), (60, 120, 40))  # yerba
d = ImageDraw.Draw(img)
for k in range(200):
    x, y = (k * 37) % 64, (k * 23) % 64
    d.point((x, y), fill=(90, 160, 60))
ruta_yerba = guardar(img, "gtasu_yerba.png")
ruta_metal = guardar(Image.new("RGB", (16, 16), (205, 205, 210)), "gtasu_metal.png")
m_g, m_y, m_m = material("gtasu_guampa", ruta_guampa), material("gtasu_yerba", ruta_yerba), material("gtasu_metal", ruta_metal)


def guampa(escala, archivo):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new()
    seg, h, r0, r1 = 16, 1.0, 0.36, 0.44
    abajo = [bm.verts.new((r0 * math.cos(2 * math.pi * k / seg), r0 * math.sin(2 * math.pi * k / seg), 0)) for k in range(seg)]
    arriba = [bm.verts.new((r1 * math.cos(2 * math.pi * k / seg), r1 * math.sin(2 * math.pi * k / seg), h)) for k in range(seg)]
    for k in range(seg):
        f = bm.faces.new((abajo[k], abajo[(k + 1) % seg], arriba[(k + 1) % seg], arriba[k]))
        f.material_index = 0
        u0, u1 = k / seg, (k + 1) / seg
        for lp, c in zip(f.loops, ((u0, 0), (u1, 0), (u1, 1), (u0, 1))):
            lp[uv].uv = c
    fb = bm.faces.new(abajo[::-1]); fb.material_index = 0
    for lp in fb.loops:
        lp[uv].uv = (0.5, 0.05)
    top = [bm.verts.new((v.co.x * 0.97, v.co.y * 0.97, h - 0.06)) for v in arriba]
    ft = bm.faces.new(top); ft.material_index = 1  # yerba
    for lp in ft.loops:
        lp[uv].uv = (0.5 + lp.vert.co.x, 0.5 + lp.vert.co.y)
    # bombilla: caño inclinado con boquilla
    def barra(a, b, r):
        import mathutils
        a, b = mathutils.Vector(a), mathutils.Vector(b)
        d_ = (b - a).normalized()
        p = d_.cross(mathutils.Vector((0, 0, 1)))
        if p.length < 1e-3:
            p = mathutils.Vector((1, 0, 0))
        p.normalize(); q = d_.cross(p)
        n = 6
        ca = [bm.verts.new(a + (p * math.cos(2 * math.pi * k / n) + q * math.sin(2 * math.pi * k / n)) * r) for k in range(n)]
        cb = [bm.verts.new(b + (p * math.cos(2 * math.pi * k / n) + q * math.sin(2 * math.pi * k / n)) * r) for k in range(n)]
        for k in range(n):
            f = bm.faces.new((ca[k], ca[(k + 1) % n], cb[(k + 1) % n], cb[k])); f.material_index = 2
            for lp in f.loops:
                lp[uv].uv = (0.5, 0.5)
    barra((0.05, 0.0, 0.55), (0.22, 0.0, 1.55), 0.035)
    barra((0.22, 0.0, 1.55), (0.36, 0.0, 1.62), 0.04)   # boquilla doblada
    for v in bm.verts:
        v.co *= escala
    exportar(bm, [m_g, m_y, m_m], archivo)


guampa(0.95, "gtasu_terere_grande.spm")
guampa(0.62, "gtasu_terere_chico.spm")

# ------------------------------------------------------------------ canasto de chipa
img = Image.new("RGB", (256, 128), (214, 160, 70))   # masa dorada
d = ImageDraw.Draw(img)
import random as _r
_r.seed(7)
for k in range(260):  # tostado irregular y grietas claras
    x, y = _r.randrange(256), _r.randrange(128)
    rr = _r.randint(2, 7)
    col = _r.choice([(176, 110, 40), (160, 95, 35), (235, 200, 120), (240, 215, 150)])
    d.ellipse([x - rr, y - rr // 2, x + rr, y + rr // 2], fill=col)
m_ch = material("gtasu_chipa", guardar(img, "gtasu_chipa.png"))
img = Image.new("RGB", (256, 64), (170, 125, 70))   # mimbre trenzado
d = ImageDraw.Draw(img)
for y in range(0, 64, 8):
    for x in range(0, 256, 16):
        o = 8 if (y // 8) % 2 else 0
        d.rounded_rectangle([x + o, y + 1, x + o + 14, y + 7], 3, fill=(195, 150, 90), outline=(120, 85, 45))
m_mi = material("gtasu_mimbre", guardar(img, "gtasu_mimbre.png"))
img = Image.new("RGB", (64, 64), (235, 235, 230))   # repasador a cuadros
d = ImageDraw.Draw(img)
for k in range(0, 64, 16):
    d.rectangle([k, 0, k + 7, 63], fill=(200, 40, 40)); d.rectangle([0, k, 63, k + 7], fill=(200, 40, 40))
m_re = material("gtasu_repasador", guardar(img, "gtasu_repasador.png"))


def chipa_canasto(archivo):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new()
    seg = 18
    # canasto: cilindro abierto, algo más ancho arriba, con un repasador en el fondo
    r0, r1, h = 0.55, 0.68, 0.38
    ab = [bm.verts.new((r0 * math.cos(2 * math.pi * k / seg), r0 * math.sin(2 * math.pi * k / seg), 0)) for k in range(seg)]
    ar = [bm.verts.new((r1 * math.cos(2 * math.pi * k / seg), r1 * math.sin(2 * math.pi * k / seg), h)) for k in range(seg)]
    for k in range(seg):
        f = bm.faces.new((ab[k], ab[(k + 1) % seg], ar[(k + 1) % seg], ar[k])); f.material_index = 1
        for lp, c in zip(f.loops, ((k / seg * 4, 0), ((k + 1) / seg * 4, 0), ((k + 1) / seg * 4, 1), (k / seg * 4, 1))):
            lp[uv].uv = c
    fb = bm.faces.new(ab[::-1]); fb.material_index = 1
    for lp in fb.loops:
        lp[uv].uv = (0.5, 0.5)
    tela = [bm.verts.new((v.co.x * 0.98, v.co.y * 0.98, h * 0.75)) for v in ar]
    ft = bm.faces.new(tela); ft.material_index = 2
    for lp in ft.loops:
        lp[uv].uv = (0.5 + lp.vert.co.x, 0.5 + lp.vert.co.y)

    # chipas: anillos (toros) apilados en montoncito
    def anillo(cx, cy, cz, R, r, inc, giro):
        nu, nv = 14, 8
        ca, sa, cg, sg = math.cos(inc), math.sin(inc), math.cos(giro), math.sin(giro)
        vs = []
        for i in range(nu):
            fila = []
            for j in range(nv):
                u, v = 2 * math.pi * i / nu, 2 * math.pi * j / nv
                x = (R + r * math.cos(v)) * math.cos(u); y = (R + r * math.cos(v)) * math.sin(u); z = r * math.sin(v) * 0.8
                y, z = y * ca - z * sa, y * sa + z * ca          # inclinación
                x, y = x * cg - y * sg, x * sg + y * cg          # giro
                fila.append(bm.verts.new((cx + x, cy + y, cz + z)))
            vs.append(fila)
        for i in range(nu):
            for j in range(nv):
                f = bm.faces.new((vs[i][j], vs[(i + 1) % nu][j], vs[(i + 1) % nu][(j + 1) % nv], vs[i][(j + 1) % nv]))
                f.material_index = 0
                for lp, (a_, b_) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                    lp[uv].uv = (a_ / nu * 2, b_ / nv)
    pila = [(0, 0, 0.42, 0.0, 0.0), (0.28, 0.12, 0.40, 0.25, 0.5), (-0.26, 0.16, 0.40, -0.2, 1.2),
            (0.05, -0.3, 0.40, 0.3, 2.0), (-0.12, -0.05, 0.56, 0.35, 0.8), (0.15, 0.1, 0.62, -0.4, 2.6),
            (0.0, 0.05, 0.76, 0.15, 1.7)]
    for (x, y, z, inc, g) in pila:
        anillo(x, y, z, 0.2, 0.085, inc, g)
    for v in bm.verts:
        v.co *= 1.15
    exportar(bm, [m_ch, m_mi, m_re], archivo)


def chipa_rosquilla(archivo):
    """Una sola chipa gigante en forma de rosquilla, parada y algo inclinada para que se lea el agujero
    mientras gira; superficie irregular (masa casera) con tostado."""
    bm = bmesh.new(); uv = bm.loops.layers.uv.new()
    _r.seed(11)
    nu, nv = 32, 14
    R, r = 0.50, 0.24
    ruido = [[1.0 + _r.uniform(-0.07, 0.07) for _ in range(nv)] for _ in range(nu)]
    for i in range(nu):  # suavizar el ruido para que sean bultos y no púas
        for j in range(nv):
            ruido[i][j] = (ruido[i][j] * 2 + ruido[i - 1][j] + ruido[(i + 1) % nu][j] + ruido[i][j - 1] + ruido[i][(j + 1) % nv]) / 6
    inc = math.radians(70)  # casi de pie
    ca, sa = math.cos(inc), math.sin(inc)
    vs = []
    for i in range(nu):
        fila = []
        for j in range(nv):
            u, v = 2 * math.pi * i / nu, 2 * math.pi * j / nv
            rr = r * ruido[i][j]
            x = (R + rr * math.cos(v)) * math.cos(u); y = (R + rr * math.cos(v)) * math.sin(u)
            z = rr * math.sin(v) * (0.85 if math.sin(v) < 0 else 1.0)  # base algo más chata
            y, z = y * ca - z * sa, y * sa + z * ca
            fila.append(bm.verts.new((x, y, z + 0.80)))
        vs.append(fila)
    for i in range(nu):
        for j in range(nv):
            f = bm.faces.new((vs[i][j], vs[(i + 1) % nu][j], vs[(i + 1) % nu][(j + 1) % nv], vs[i][(j + 1) % nv]))
            for lp, (a_, b_) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                lp[uv].uv = (a_ / nu * 3, b_ / nv)
    exportar(bm, [m_ch], archivo)


chipa_rosquilla("gtasu_chipa.spm")

# ------------------------------------------------------------------ barrera de tránsito
img = Image.new("RGB", (512, 128), (245, 245, 245))
d = ImageDraw.Draw(img)
for k in range(-2, 12):  # franjas diagonales naranja y blanco
    x = k * 56
    d.polygon([(x, 0), (x + 28, 0), (x + 28 - 128 * 0.45, 128), (x - 128 * 0.45, 128)], fill=(240, 110, 15))
_f = ImageFont.truetype(FUENTE, 44)
_w = d.textlength("TRÁNSITO", font=_f)
d.rectangle([256 - _w / 2 - 18, 28, 256 + _w / 2 + 18, 100], fill=(20, 40, 110))
d.text((256 - _w / 2, 38), "TRÁNSITO", font=_f, fill=(255, 255, 255))
ruta_b = guardar(img, "gtasu_barrera_pmt.png")
ruta_pata = guardar(Image.new("RGB", (16, 16), (40, 40, 40)), "gtasu_pata.png")
m_b, m_p = material("gtasu_barrera_pmt", ruta_b), material("gtasu_pata", ruta_pata)
bm = bmesh.new(); uv = bm.loops.layers.uv.new()


def caja(c, t, mi, rect=None):
    cx, cy, cz = c; sx, sy, sz = (x / 2 for x in t)
    v = [bm.verts.new((cx + dx * sx, cy + dy * sy, cz + dz * sz))
         for dx, dy, dz in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))]
    for idx in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (3, 0, 4, 7), (1, 2, 6, 5)):
        f = bm.faces.new([v[i] for i in idx]); f.material_index = mi
        uv_caja(bm, uv, f, rect or (0.45, 0.45, 0.55, 0.55))


caja((0, 0, 0.85), (2.2, 0.08, 0.45), 0, (0, 0, 1, 1))   # tablero con franjas
caja((0, 0, 0.35), (2.2, 0.08, 0.2), 0, (0, 0, 1, 0.3))  # travesaño bajo
for x in (-0.95, 0.95):
    caja((x, -0.25, 0.5), (0.08, 0.08, 1.0), 1)            # patas en A
    caja((x, 0.25, 0.5), (0.08, 0.08, 1.0), 1)
exportar(bm, [m_b, m_p], "gtasu_barrera_pmt.spm")

# ícono del HUD: la barrera de tránsito vista de frente
ico = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
d = ImageDraw.Draw(ico)
for x in (22, 98):
    d.rectangle([x, 40, x + 8, 112], fill=(30, 30, 30))                     # patas
tabla = Image.new("RGB", (124, 34), (245, 245, 245)); dt = ImageDraw.Draw(tabla)
for k in range(-2, 12):
    x = k * 18
    dt.polygon([(x, 0), (x + 9, 0), (x + 9 - 15, 34), (x - 15, 34)], fill=(240, 110, 15))
ico.paste(tabla, (2, 30))
d.rectangle([2, 30, 125, 63], outline=(30, 30, 30), width=2)
d.rectangle([22, 36, 106, 58], fill=(20, 40, 110))
f = ImageFont.truetype(FUENTE, 15)
w = d.textlength("TRÁNSITO", font=f)
d.text((64 - w / 2, 38), "TRÁNSITO", font=f, fill=(255, 255, 255))
d.rectangle([2, 80, 125, 92], fill=(240, 110, 15), outline=(30, 30, 30), width=2)  # travesaño
ico.save(os.path.join(DEST, "..", "..", "stk-code", "data", "gui", "icons", "gtasu_barrera-icon.png"))
print("ICONO barrera")
if PREVIEW:
    from mathutils import Vector
    sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = False
    sc.render.resolution_x, sc.render.resolution_y = 900, 400
    sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True
    sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.6, 0.75, 0.9, 1)
    sl = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN")); sl.data.energy = 4
    sl.rotation_euler = (0.7, 0.2, 0.5); sc.collection.objects.link(sl)
    cd = bpy.data.cameras.new("c"); cd.lens = 35; cam = bpy.data.objects.new("c", cd)
    sc.collection.objects.link(cam); sc.camera = cam
    cam.location = (3.9, -10.5, 3.0)
    cam.rotation_euler = (Vector((3.9, 0, 0.7)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = PREVIEW; bpy.ops.render.render(write_still=True)
print("ITEMS OK")
