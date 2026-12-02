#!/usr/bin/env python3
"""
KartSuncion - Abre el juego, captura SOLO su ventana y lo cierra.
Uso: python3 captura_juego.py SALIDA.png [segundos_de_espera] [argumentos del juego...]
Ej.: python3 captura_juego.py menu.png 12
     python3 captura_juego.py carrera.png 40 -N --track=asu_villamorra --laps=1
"""
import os, subprocess, sys, time

salida = os.path.abspath(sys.argv[1])
espera = float(sys.argv[2]) if len(sys.argv) > 2 else 12
extra = sys.argv[3:]
raiz = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "stk-code", "cmake_build")
# KS_EXE: probar otro ejecutable (por ejemplo el lanzador de una versión para descargar)
exe = os.environ.get("KS_EXE")
log = open(os.environ["KS_LOG"], "w") if os.environ.get("KS_LOG") else subprocess.DEVNULL
juego = subprocess.Popen([exe] + extra if exe else ["./bin/supertuxkart"] + extra,
                         cwd=os.path.dirname(exe) if exe else raiz, stdout=log, stderr=log)
ventana, t0 = None, time.time()
try:
    while time.time() - t0 < espera + 30:
        if ventana is None:
            for ln in subprocess.run(["wmctrl", "-lp"], capture_output=True, text=True).stdout.splitlines():
                campos = ln.split()
                if len(campos) > 2 and campos[2] == str(juego.pid):  # solo la ventana de este proceso
                    ventana = campos[0]
        if ventana and time.time() - t0 >= espera:
            subprocess.run(["wmctrl", "-i", "-a", ventana])  # al frente: import copia lo que se ve
            time.sleep(1.5)
            subprocess.run(["import", "-window", ventana, salida], check=True)
            print("CAPTURA", salida)
            break
        time.sleep(0.5)
    else:
        print("No encontré la ventana del juego")
finally:
    juego.terminate()
    try:
        juego.wait(5)
    except subprocess.TimeoutExpired:
        juego.kill()
