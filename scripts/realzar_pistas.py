#!/usr/bin/env python3
"""
KartSuncion v1.1 - aplica la mejora gráfica a las pistas ya generadas sin regenerar la
geometría: vuelve a pintar las texturas de fachadas/paredes/azoteas (texturas_gtasu.py) en la
carpeta de cada pista y agrega a su materials.xml las líneas del relieve (normal map).
Uso: python3 scripts/realzar_pistas.py [pista ...]   (sin argumentos: todas las asu_* salvo el Mercado 4)
"""
import glob, os, re, subprocess, sys
RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
pistas = sys.argv[1:] or sorted(os.path.basename(p) for p in glob.glob(os.path.join(RAIZ, "stk-assets/tracks/asu_*"))
                                if not p.endswith("mercado4"))
for pista in pistas:
    carpeta = os.path.join(RAIZ, "stk-assets/tracks", pista)
    subprocess.run([sys.executable, os.path.join(RAIZ, "scripts/texturas_gtasu.py"), carpeta], check=True,
                   stdout=subprocess.DEVNULL)
    mat = os.path.join(carpeta, "materials.xml")
    t = open(mat, encoding="utf-8").read()
    t = re.sub(r'\s*<material name="gtasu_(fachada_pb|fachada_piso|pared)_\d+\.png" normal-map="[^"]*"/>', "", t)
    t = re.sub(r'\s*<material name="gtasu_techo\.png" normal-map="[^"]*"/>', "", t)
    lineas = "".join('  <material name="%s.png" normal-map="%s_Normal.png"/>\n' % (b, b)
                     for k in range(8) for b in ("gtasu_fachada_pb_%d" % k, "gtasu_fachada_piso_%d" % k, "gtasu_pared_%d" % k))
    lineas += '  <material name="gtasu_techo.png" normal-map="gtasu_techo_Normal.png"/>\n'
    t = t.replace("</materials>", lineas + "</materials>")
    open(mat, "w", encoding="utf-8").write(t)
    print("realzada", pista)
