#!/usr/bin/env python3
"""
KartSuncion - Achica los recursos de una versión para descargar.

Uso: python3 recortar_recursos.py CARPETA_RECURSOS CARPETA_DATA RUTA/stk-code/src
     (CARPETA_RECURSOS: la de karts/, tracks/, textures/...; CARPETA_DATA: stk-code/data)

Los recursos de SuperTuxKart traen texturas, objetos y pistas de todo su juego; KartSuncion
usa una parte. Este script:
  - deja solo la música que usa el juego (menús, eventos y pistas);
  - quita las pistas del modo historia y el material "en desarrollo" (wip-*), que no se usan;
  - arma la lista de texturas usadas buscando nombres de imagen dentro de los modelos (.spm,
    .b3d), de todos los .xml y .stkgui (salvo la lista general de materiales) y del código del
    motor, y quita de assets/textures/ las que no aparecen en ningún lado.
Hay que probar el juego con gráficos después de recortar (el registro avisa si falta algo).
"""
import os, re, sys

assets, data, src = sys.argv[1], sys.argv[2], sys.argv[3]
SOBRAN = ["wip-library", "wip-tracks", "tracks/overworld", "tracks/introcutscene",
          "tracks/introcutscene2", "tracks/endcutscene", "tracks/tutorial"]


def borrar(p):
    if os.path.isdir(p):
        for dp, dn, fn in os.walk(p, topdown=False):
            for f in fn:
                os.remove(os.path.join(dp, f))
            for d in dn:
                os.rmdir(os.path.join(dp, d))
        os.rmdir(p)


antes = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fn in os.walk(assets) for f in fn)
for s in SOBRAN:
    borrar(os.path.join(assets, s))

# música: solo la que usa el juego
mus = os.path.join(assets, "music")
usadas = set(re.findall(r'"([\w\-]+\.music)"', open(os.path.join(data, "stk_config.xml")).read()))
for t in __import__("glob").glob(os.path.join(assets, "tracks", "*", "track.xml")):
    usadas |= set(re.findall(r'music\s*=\s*"([^"]+\.music)"', open(t, encoding="utf-8").read()))
conservar = set(usadas)
for m in usadas:
    p = os.path.join(mus, m)
    if os.path.exists(p):
        conservar |= set(re.findall(r'(?:file|fast-filename)\s*=\s*"([^"]+)"', open(p, encoding="utf-8").read()))
sobra = [f for f in os.listdir(mus) if (f.endswith(".music") or f.endswith(".ogg")) and f not in conservar]
for f in sobra:
    os.remove(os.path.join(mus, f))
print("   música: %d temas usados, %d archivos de sobra quitados" % (len(usadas), len(sobra)))

NOMBRE = re.compile(rb"[\w\-\.]+\.(?:png|jpg|jpeg|PNG|JPG|dds|webp)")
usados = set()
mat_global = os.path.normpath(os.path.join(assets, "textures", "materials.xml"))
for base in (assets, data, src):
    for dp, _, fn in os.walk(base):
        for f in fn:
            p = os.path.join(dp, f)
            ext = f.lower().rsplit(".", 1)[-1]
            if os.path.normpath(p) == mat_global:
                continue
            if ext in ("spm", "b3d", "xml", "stkgui", "music", "cpp", "hpp", "c", "h", "txt", "json"):
                try:
                    datos = open(p, "rb").read()
                except OSError:
                    continue
                for m in NOMBRE.findall(datos):
                    usados.add(m.decode("utf-8", "ignore").lower())

# las texturas usadas por materiales pueden pedir mapas extra (normal, brillo...) del mismo nombre base
bases = {u.rsplit(".", 1)[0] for u in usados}
tex = os.path.join(assets, "textures")
quitadas = 0
for dp, _, fn in os.walk(tex):
    for f in fn:
        low = f.lower()
        if not low.rsplit(".", 1)[-1] in ("png", "jpg", "jpeg", "dds", "webp"):
            continue
        b = low.rsplit(".", 1)[0]
        relacionada = any(b.startswith(x + "_") or b.startswith(x + "-") for x in bases if len(x) > 4)
        if low not in usados and b not in bases and not relacionada:
            os.remove(os.path.join(dp, f)); quitadas += 1

despues = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fn in os.walk(assets) for f in fn)
print("   recursos: %d texturas sin uso quitadas, %.0f MB -> %.0f MB"
      % (quitadas, antes / 2**20, despues / 2**20))

# la lista general de materiales nombra todas las texturas de SuperTuxKart: se quitan las
# entradas de las que ya no están (si no, el juego avisa "Cannot determine texture full path")
existentes = {f.lower() for dp, _, fn in os.walk(assets) for f in fn}
if os.path.exists(mat_global):
    txt = open(mat_global, encoding="utf-8").read()
    patron = re.compile(r'\s*<material\s+name="([^"]+)"(?:[^>]*/>|.*?</material>)', re.S)
    n0 = len(patron.findall(txt))
    txt = patron.sub(lambda m: m.group(0) if m.group(1).lower() in existentes else "", txt)
    open(mat_global, "w", encoding="utf-8").write(txt)
    print("   materiales: %d de %d entradas conservadas" % (len(patron.findall(txt)), n0))
