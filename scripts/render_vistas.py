"""
KartSuncion - Renderiza vistas de control de una pista generada (sin abrir Blender).
Uso: blender -b blender/CODE.blend -noaudio --python render_vistas.py -- SALIDA_DIR [ancho] [alto]
Los árboles (nodos de biblioteca) solo aparecen en el juego, no en estos renders.
"""
import bpy, json, math, os, sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
salida = argv[0]; W = int(argv[1]) if len(argv) > 1 else 960; H = int(argv[2]) if len(argv) > 2 else 540
os.makedirs(salida, exist_ok=True)
vistas = json.load(open(os.path.splitext(bpy.data.filepath)[0] + "_vistas.json"))
sc = bpy.context.scene
for ob in sc.objects:  # ocultar objetos técnicos
    if ob.get("type") in ("main-driveline", "check") or ob.type == "EMPTY":
        ob.hide_render = True
techada = "techo" in bpy.data.objects  # pista bajo techo (Mercado 4): luz ambiente plana, como en el juego
if techada:
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "FLAT"; sc.display.shading.color_type = "TEXTURE"
    sc.display.render_aa = "8"
    for m in bpy.data.materials:  # recortes con transparencia (ropa colgada, banderines)
        m.blend_method = "CLIP"
        if m.use_nodes:
            tn = next((nd for nd in m.node_tree.nodes if nd.type == "TEX_IMAGE"), None)
            bs = m.node_tree.nodes.get("Principled BSDF")
            if tn and bs and tn.image and tn.image.depth == 32:
                m.node_tree.links.new(tn.outputs["Alpha"], bs.inputs["Alpha"])
else:
    sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.device = "CPU"
    sc.cycles.use_denoising = False
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.world = sc.world or bpy.data.worlds.new("cielo")
sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.75, 0.95, 1)
sc.world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
sol = next((o for o in sc.objects if o.type == "LIGHT"), None)
if sol:
    sol.data.energy = 4.0
    sol.rotation_euler = (math.radians(40), 0, math.radians(30))
cam_d = bpy.data.cameras.new("cam"); cam_d.lens = 22; cam_d.clip_end = 2000
cam = bpy.data.objects.new("cam", cam_d); sc.collection.objects.link(cam); sc.camera = cam
for v in vistas:
    ojo, mira = Vector(v["ojo"]), Vector(v["mira"])
    cam.location = ojo
    cam.rotation_euler = (mira - ojo).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(salida, v["nombre"] + ".png")
    bpy.ops.render.render(write_still=True)
    print("RENDER", sc.render.filepath)
