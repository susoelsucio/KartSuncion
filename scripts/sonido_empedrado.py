#!/usr/bin/env python3
"""
KartSuncion - Sintetiza el "tacatacataca" de las ruedas sobre el empedrado.

Uso: python3 sonido_empedrado.py SALIDA.wav
Luego se convierte a OGG Vorbis con Blender (ver 03_generar_pista.sh).

Bucle de 2 s, mono, 44.1 kHz: golpes graves cortos (rueda contra piedra) con
ritmo irregular, más un repiqueteo agudo (suspensión y carrocería). El motor
sube el tono con la velocidad, así que a fondo el traqueteo se acelera.
"""
import math, random, struct, sys, wave

RATE = 44100
DUR = 2.0
N = int(RATE * DUR)


def main():
    random.seed(7)
    buf = [0.0] * N
    t = 0.0
    while t < DUR:
        amp = random.uniform(0.55, 1.0)
        f0 = random.uniform(70, 120)          # golpe grave
        dec = random.uniform(0.018, 0.035)
        i0 = int(t * RATE)
        for k in range(int(0.09 * RATE)):
            i = (i0 + k) % N                  # envuelve: bucle sin cortes
            tt = k / RATE
            env = math.exp(-tt / dec)
            ruido = random.uniform(-1, 1) * math.exp(-tt / 0.006)
            buf[i] += amp * env * (0.8 * math.sin(2 * math.pi * f0 * tt) + 0.5 * ruido)
        if random.random() < 0.6:             # repiqueteo agudo
            j0 = i0 + int(random.uniform(0.01, 0.03) * RATE)
            fa = random.uniform(900, 1600)
            for k in range(int(0.025 * RATE)):
                i = (j0 + k) % N
                tt = k / RATE
                buf[i] += 0.25 * amp * math.exp(-tt / 0.004) * math.sin(2 * math.pi * fa * tt)
        t += random.uniform(0.06, 0.11)       # ~12 golpes por segundo, irregulares
    pico = max(abs(x) for x in buf) or 1.0
    with wave.open(sys.argv[1], "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(32000 * x / pico * 0.9)) for x in buf))
    print("SONIDO: %s (%.1f s)" % (sys.argv[1], DUR))


if __name__ == "__main__":
    main()
