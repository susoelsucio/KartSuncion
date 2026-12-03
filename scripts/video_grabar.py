#!/usr/bin/env python3
"""Lanza KartSuncion con la IA manejando y graba su ventana + el audio del sistema.
Uso: grabar_clip.py SALIDA.mkv SEGUNDOS args_del_juego..."""
import os, subprocess, sys, time, signal
salida, dur, extra = os.path.abspath(sys.argv[1]), float(sys.argv[2]), sys.argv[3:]
raiz = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "stk-code", "cmake_build")
log = open(salida + ".log", "w")
juego = subprocess.Popen(["./bin/supertuxkart"] + extra, cwd=raiz, stdout=log, stderr=log)
sink = subprocess.run(["pactl", "get-default-sink"], capture_output=True, text=True).stdout.strip()
ventana, t0 = None, time.time()
try:
    while ventana is None and time.time() - t0 < 60:
        for ln in subprocess.run(["wmctrl", "-lp"], capture_output=True, text=True).stdout.splitlines():
            c = ln.split()
            if len(c) > 2 and c[2] == str(juego.pid):
                ventana = c[0]
        time.sleep(0.2)
    if not ventana:
        sys.exit("sin ventana")
    subprocess.run(["wmctrl", "-i", "-a", ventana])
    xid = int(ventana, 16)
    rec = subprocess.Popen(["gst-launch-1.0", "-e",
        "ximagesrc", f"xid={xid}", "use-damage=false", "show-pointer=false", "!",
        "video/x-raw,framerate=30/1", "!", "queue", "!", "videoconvert", "!", "video/x-raw,format=I420", "!",
        "x264enc", "speed-preset=ultrafast", "qp-min=14", "qp-max=20", "pass=quant", "quantizer=18", "!", "queue", "!", "mux.",
        "pulsesrc", f"device={sink}.monitor", "!", "audio/x-raw,rate=48000,channels=2", "!", "queue", "!",
        "audioconvert", "!", "flacenc", "!", "queue", "!", "mux.",
        "matroskamux", "name=mux", "!", "filesink", f"location={salida}"],
        stdout=subprocess.DEVNULL, stderr=log)
    t1 = time.time()
    while time.time() - t1 < dur and juego.poll() is None:
        time.sleep(0.2)
    rec.send_signal(signal.SIGINT); rec.wait(20)
    print("OK", salida, round(time.time() - t1, 1), "s; ventana abierta a los", round(t1 - t0, 1))
finally:
    juego.terminate()
    try: juego.wait(5)
    except subprocess.TimeoutExpired: juego.kill()
