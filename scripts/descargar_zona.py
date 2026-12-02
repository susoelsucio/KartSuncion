#!/usr/bin/env python3
"""
KartSuncion - Descarga calles (y agua) de OpenStreetMap alrededor de un punto.

Uso:
  python3 descargar_zona.py LAT LON RADIO_M SALIDA.json            # calles de la zona
  python3 descargar_zona.py --buscar "Avenida X" SALIDA.json        # puntos de una calle en Asunción

Reintenta con espera creciente si el servidor público de Overpass está saturado.
Datos: © OpenStreetMap contributors (ODbL).
"""
import json, math, sys, time, urllib.parse, urllib.request

SERVIDOR = "https://overpass-api.de/api/interpreter"
ASUNCION = (-25.36, -57.68, -25.24, -57.52)


def consultar(q, salida):
    espera = 5
    for intento in range(7):
        try:
            datos = urllib.parse.urlencode({"data": q}).encode()
            req = urllib.request.Request(SERVIDOR, data=datos, headers={"User-Agent": "KartSuncion-dev/0.1"})
            txt = urllib.request.urlopen(req, timeout=120).read().decode("utf-8")
            d = json.loads(txt)
            json.dump(d, open(salida, "w", encoding="utf-8"))
            return d
        except Exception as ex:
            print("  servidor ocupado (%s); reintento en %d s" % (type(ex).__name__, espera))
            time.sleep(espera)
            espera *= 2
    raise SystemExit("No pude descargar de Overpass")


def main():
    if sys.argv[1] == "--buscar":
        nombre, salida = sys.argv[2], sys.argv[3]
        s, w, n, e = ASUNCION
        q = '[out:json][timeout:90];way["highway"]["name"="%s"](%f,%f,%f,%f);out tags geom;' % (nombre, s, w, n, e)
        d = consultar(q, salida)
        print("BUSCAR: %d tramos de %s" % (len(d["elements"]), nombre))
        return
    lat, lon, radio, salida = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
    dlat = radio / 110540.0
    dlon = radio / (111320.0 * math.cos(math.radians(lat)))
    bb = "(%f,%f,%f,%f)" % (lat - dlat, lon - dlon, lat + dlat, lon + dlon)
    q = ('[out:json][timeout:90];(way["highway"~"trunk|trunk_link|primary|secondary|tertiary|residential|unclassified|'
         'primary_link|secondary_link|tertiary_link|living_street"]%s;'
         'way["natural"="water"]%s;way["water"]%s;way["waterway"="riverbank"]%s;);out geom;') % (bb, bb, bb, bb)
    d = consultar(q, salida)
    calles = sum(1 for x in d["elements"] if "highway" in x.get("tags", {}))
    print("ZONA: %d tramos de calle, %d elementos de agua -> %s" % (calles, len(d["elements"]) - calles, salida))


if __name__ == "__main__":
    main()
