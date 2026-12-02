import bpy, bmesh, sys, os, math
sys.path.insert(0, sys.argv[sys.argv.index("--") + 1])
import caos_urbano as C, blender_pista as P
from mathutils import Vector
carpeta = sys.argv[sys.argv.index("--") + 2]; salida = sys.argv[sys.argv.index("--") + 3]
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
mats = P.Materiales("/nonexistent", carpeta)
def poner(m, nombre, x, y, rot=0):
    me = bpy.data.meshes.new(nombre); bmesh.ops.recalc_face_normals(m.bm, faces=m.bm.faces); m.bm.to_mesh(me)
    for t in m.texs: me.materials.append(mats(t))
    ob = bpy.data.objects.new(nombre, me); ob.location = (x, y, 0); ob.rotation_euler[2] = rot
    bpy.context.scene.collection.objects.link(ob)
poner(C.colectivo("gtasu_colectivo_0.png"), "bus", 0, 4, 0)
poner(C.auto(24), "auto", -3, -1, 0.4)
poner(C.moto(25, 9, 27), "moto", 2.5, -1.5, 0.3)
for k, c in enumerate((0, 1, 2, 3)): poner(C.perro(c), "perro%d" % k, -1 + k * 1.0, -3.2, 0.6)
for k in range(3): poner(C.peaton(8 + k, 11, 16 + k, 20), "peaton%d" % k, 4.5 + k * 0.8, -3.5, -0.4)
me = bpy.data.meshes.new("suelo"); bm = bmesh.new()
for v in ((-30, -30, 0), (30, -30, 0), (30, 30, 0), (-30, 30, 0)): bm.verts.new(v)
bm.faces.new(bm.verts); bm.to_mesh(me); suelo = bpy.data.objects.new("suelo", me); bpy.context.scene.collection.objects.link(suelo)
sc = bpy.context.scene; sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = False; sc.render.resolution_x, sc.render.resolution_y = 900, 500
sc.world = bpy.data.worlds.new("w"); sc.world.use_nodes = True; sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.6, 0.75, 0.9, 1)
sl = bpy.data.objects.new("sol", bpy.data.lights.new("sol", "SUN")); sl.data.energy = 4; sl.rotation_euler = (0.7, 0.2, 0.5); sc.collection.objects.link(sl)
cd = bpy.data.cameras.new("c"); cd.lens = 30; cam = bpy.data.objects.new("c", cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (5, -14, 5.5); cam.rotation_euler = (Vector((0.5, 0.5, 0.8)) - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.render.filepath = salida; bpy.ops.render.render(write_still=True); print("RENDER OK")
