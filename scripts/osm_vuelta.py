#!/usr/bin/env python3
"""
KartSuncion - Busca automáticamente una vuelta cerrada de manzanas en datos OSM.

Uso:
  python3 osm_vuelta.py ENTRADA_OSM.json SALIDA_VUELTA.json [--min 900] [--max 1700] [--elegir N]

ENTRADA: respuesta JSON de Overpass ("way[highway] ... out geom;")
SALIDA : polilínea cerrada en metros locales (x=este, y=norte, z=altura),
         con nombre de calle, tipo de vía y pavimento de cada punto.
"""
import argparse, json, math, sys, urllib.request
from collections import defaultdict

VIAS = {"trunk": 3.2, "trunk_link": 2.0, "primary": 3.0, "secondary": 2.5, "tertiary": 2.0, "residential": 1.0,
        "primary_link": 2.0, "secondary_link": 1.5, "tertiary_link": 1.2,
        "unclassified": 0.8, "living_street": 0.5}


def cargar(path):
    d = json.load(open(path, encoding="utf-8"))
    ways = [e for e in d["elements"] if e.get("type") == "way" and e.get("tags", {}).get("highway") in VIAS]
    lats = [g["lat"] for w in ways for g in w["geometry"]]
    lons = [g["lon"] for w in ways for g in w["geometry"]]
    lat0, lon0 = (min(lats) + max(lats)) / 2, (min(lons) + max(lons)) / 2
    kx, ky = 111320 * math.cos(math.radians(lat0)), 110540
    nodos, aristas = {}, {}
    for w in ways:
        t = w["tags"]
        attr = (t.get("name", "(sin nombre)"), t["highway"], t.get("surface", "asphalt"))
        for nid, g in zip(w["nodes"], w["geometry"]):
            nodos[nid] = ((g["lon"] - lon0) * kx, (g["lat"] - lat0) * ky, g["lat"], g["lon"])
        for a, b in zip(w["nodes"], w["nodes"][1:]):
            if a != b:
                aristas[frozenset((a, b))] = attr
    return nodos, aristas, (lat0, lon0)


def simplificar(nodos, aristas):
    """Colapsa nodos de grado 2 en cadenas entre intersecciones."""
    vec = defaultdict(set)
    for e in aristas:
        a, b = tuple(e)
        vec[a].add(b); vec[b].add(a)
    inter = {n for n, v in vec.items() if len(v) != 2}
    cadenas, vistas = [], set()
    for s in inter:
        for nb in vec[s]:
            if frozenset((s, nb)) in vistas:
                continue
            path = [s, nb]; vistas.add(frozenset((s, nb)))
            while path[-1] not in inter:
                cur = path[-1]
                nxt = [x for x in vec[cur] if x != path[-2]]
                if not nxt:
                    break
                path.append(nxt[0]); vistas.add(frozenset((cur, nxt[0])))
                if path[-1] == s:
                    break
            if path[-1] in inter and path[0] != path[-1]:
                cadenas.append(path)
    return cadenas


def caras(nodos, cadenas):
    """Recorre el grafo plano y devuelve sus caras (manzanas)."""
    salientes = defaultdict(list)  # nodo -> [(angulo, id_cadena, sentido)]
    for i, c in enumerate(cadenas):
        for sentido, (a, b) in ((1, (c[0], c[1])), (-1, (c[-1], c[-2]))):
            ang = math.atan2(nodos[b][1] - nodos[a][1], nodos[b][0] - nodos[a][0])
            salientes[a].append((ang, i, sentido))
    for n in salientes:
        salientes[n].sort()
    usados, resultado = set(), []
    for i in range(len(cadenas)):
        for s in (1, -1):
            if (i, s) in usados:
                continue
            cara, cur = [], (i, s)
            while cur not in usados:
                usados.add(cur); cara.append(cur)
                ci, cs = cur
                fin = cadenas[ci][-1] if cs == 1 else cadenas[ci][0]
                prev = cadenas[ci][-2] if cs == 1 else cadenas[ci][1]
                ang_in = math.atan2(nodos[prev][1] - nodos[fin][1], nodos[prev][0] - nodos[fin][0])
                lst = salientes[fin]
                # siguiente arista en sentido horario desde la de llegada -> cara a la izquierda
                k = min(range(len(lst)), key=lambda j: ((ang_in - lst[j][0]) % (2 * math.pi)) or 99)
                cur = (lst[k][1], lst[k][2])
                if len(cara) > 500:
                    break
            resultado.append(cara)
    return resultado


def puntos_de(cadenas, ciclo):
    pts = []
    for ci, cs in ciclo:
        c = cadenas[ci] if cs == 1 else cadenas[ci][::-1]
        pts.extend(c[:-1])
    return pts


def area(nodos, pts):
    return 0.5 * sum(nodos[a][0] * nodos[b][1] - nodos[b][0] * nodos[a][1] for a, b in zip(pts, pts[1:] + pts[:1]))


def perimetro(nodos, pts):
    return sum(math.dist(nodos[a][:2], nodos[b][:2]) for a, b in zip(pts, pts[1:] + pts[:1]))


def ordenar_ciclo(cadenas, ids):
    """Une cadenas sueltas en un único ciclo simple, o None."""
    grado = defaultdict(list)
    for i in ids:
        grado[cadenas[i][0]].append(i); grado[cadenas[i][-1]].append(i)
    if any(len(v) != 2 for v in grado.values()):
        return None
    ids = set(ids); first = next(iter(ids))
    ciclo, nodo, cur = [(first, 1)], cadenas[first][-1], first
    while True:
        nxt = [i for i in grado[nodo] if i != cur]
        if not nxt or nxt[0] == first:
            break
        cur = nxt[0]
        s = 1 if cadenas[cur][0] == nodo else -1
        ciclo.append((cur, s)); nodo = cadenas[cur][-1] if s == 1 else cadenas[cur][0]
    return ciclo if len(ciclo) == len(ids) else None


def giros_bruscos(nodos, pts):
    n, cnt = len(pts), 0
    for i in range(n):
        a, b, c = nodos[pts[i - 1]], nodos[pts[i]], nodos[pts[(i + 1) % n]]
        v1, v2 = (b[0] - a[0], b[1] - a[1]), (c[0] - b[0], c[1] - b[1])
        if math.hypot(*v1) < 1 or math.hypot(*v2) < 1:
            continue
        ang = abs(math.degrees(math.atan2(v1[0] * v2[1] - v1[1] * v2[0], v1[0] * v2[0] + v1[1] * v2[1])))
        if ang > 45:
            cnt += 1
    return cnt


def separacion_minima(nodos, pts, paso=8.0, contiguo=80.0):
    """Distancia mínima entre tramos de la vuelta que no son contiguos (detecta penínsulas
    angostas, como ida y vuelta por las dos manos de una avenida)."""
    m, s = [], 0.0
    for a, b in zip(pts, pts[1:] + pts[:1]):
        pa, pb = nodos[a][:2], nodos[b][:2]
        L = math.dist(pa, pb); k = max(1, int(L / paso))
        for j in range(k):
            u = j / k
            m.append((pa[0] + (pb[0] - pa[0]) * u, pa[1] + (pb[1] - pa[1]) * u, s + L * u))
        s += L
    mejor = 1e9
    for i in range(len(m)):
        for j in range(i + 1, len(m)):
            ds = abs(m[i][2] - m[j][2]); ds = min(ds, s - ds)
            if ds > contiguo:
                d = math.dist(m[i][:2], m[j][:2])
                if d < mejor:
                    mejor = d
    return mejor


def elevaciones(latlons):
    """Altura del terreno (Open-Meteo, DEM Copernicus 90 m). Sin red -> 0."""
    out = []
    try:
        for i in range(0, len(latlons), 100):
            lote = latlons[i:i + 100]
            url = ("https://api.open-meteo.com/v1/elevation?latitude=" + ",".join("%.6f" % a for a, _ in lote)
                   + "&longitude=" + ",".join("%.6f" % b for _, b in lote))
            out += json.load(urllib.request.urlopen(url, timeout=30))["elevation"]
        return out
    except Exception as ex:
        print("Aviso: sin datos de elevación (%s); la pista será plana." % ex)
        return [0.0] * len(latlons)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entrada"); ap.add_argument("salida")
    ap.add_argument("--min", type=float, default=900); ap.add_argument("--max", type=float, default=1700)
    ap.add_argument("--max-manzanas", type=int, default=6)
    ap.add_argument("--elegir", type=int, default=1, help="1 = la mejor; 2 = la segunda...")
    ap.add_argument("--calle", default=None, help="la vuelta tiene que recorrer esta calle (parte del nombre)")
    ap.add_argument("--minimo-calle", type=float, default=0.2, help="fracción mínima de la vuelta sobre --calle")
    ap.add_argument("--compacidad-min", type=float, default=0.3, help="0..1: rechaza vueltas muy alargadas")
    ap.add_argument("--separacion-min", type=float, default=35.0,
                    help="m: los tramos no contiguos no pueden pasar más cerca (calzadas superpuestas)")
    a = ap.parse_args()

    nodos, aristas, centro = cargar(a.entrada)
    cadenas = simplificar(nodos, aristas)
    attr_cadena = [aristas[frozenset((c[0], c[1]))] for c in cadenas]
    todas = caras(nodos, cadenas)
    areas = [area(nodos, puntos_de(cadenas, f)) for f in todas]
    # la cara exterior es la de mayor área absoluta; las manzanas tienen el signo contrario
    signo = -1 if areas[max(range(len(areas)), key=lambda i: abs(areas[i]))] > 0 else 1
    manzanas = [f for f, ar in zip(todas, areas) if ar * signo > 200]
    print("Intersecciones: %d  tramos: %d  manzanas: %d" % (
        len({c[0] for c in cadenas} | {c[-1] for c in cadenas}), len(cadenas), len(manzanas)))

    cad_de = [set(ci for ci, _ in f) for f in manzanas]
    vecinas = defaultdict(set)
    duenos = defaultdict(list)
    for k, s in enumerate(cad_de):
        for ci in s:
            duenos[ci].append(k)
    for lst in duenos.values():
        for x in lst:
            vecinas[x].update(y for y in lst if y != x)

    vistos, candidatos = set(), []
    frontera = [frozenset([k]) for k in range(len(manzanas))]
    for _ in range(a.max_manzanas):
        nueva = []
        for grupo in frontera:
            if grupo in vistos:
                continue
            vistos.add(grupo)
            cuenta = defaultdict(int)
            for k in grupo:
                for ci in cad_de[k]:
                    cuenta[ci] += 1
            borde = [ci for ci, v in cuenta.items() if v == 1]
            ciclo = ordenar_ciclo(cadenas, borde)
            if ciclo:
                pts = puntos_de(cadenas, ciclo)
                P = perimetro(nodos, pts)
                if a.min <= P <= a.max:
                    largo = defaultdict(float)
                    for ci, _ in ciclo:
                        c = cadenas[ci]
                        largo[ci] = sum(math.dist(nodos[x][:2], nodos[y][:2]) for x, y in zip(c, c[1:]))
                    calidad = sum(VIAS[attr_cadena[ci][1]] * largo[ci] for ci, _ in ciclo) / P
                    compacidad = 4 * math.pi * abs(area(nodos, pts)) / P ** 2
                    giros = giros_bruscos(nodos, pts)
                    nombres = len({attr_cadena[ci][0] for ci, _ in ciclo})
                    puntaje = calidad * 2 + compacidad * 2 - abs(P - 1300) / 400 + min(giros, 8) * 0.15 + min(nombres, 6) * 0.1
                    if compacidad < a.compacidad_min:
                        puntaje = None  # tiras largas (p. ej. ida y vuelta por las dos manos de una avenida)
                    elif a.calle:
                        en_calle = sum(largo[ci] for ci, _ in ciclo
                                       if a.calle.lower() in attr_cadena[ci][0].lower()) / P
                        if en_calle < a.minimo_calle:
                            puntaje = None
                        else:
                            puntaje += 8 * min(en_calle, 0.45)
                    if puntaje is not None:
                        candidatos.append((puntaje, P, len(grupo), giros, ciclo))
            for k in grupo:
                for v in vecinas[k]:
                    if v not in grupo:
                        nueva.append(grupo | {v})
        frontera = nueva

    if not candidatos:
        sys.exit("No encontré ninguna vuelta entre %.0f y %.0f m. Prueba otros --min/--max." % (a.min, a.max))
    candidatos.sort(key=lambda c: -c[0])
    unicos, firmas, descartadas = [], set(), 0
    for c in candidatos:
        f = frozenset(ci for ci, _ in c[4])
        if f in firmas:
            continue
        firmas.add(f)
        if separacion_minima(nodos, puntos_de(cadenas, c[4])) < a.separacion_min:
            descartadas += 1
            continue
        unicos.append(c)
        if len(unicos) >= max(5, a.elegir):
            break
    print("Descartadas por tramos demasiado juntos: %d" % descartadas)
    if not unicos:
        sys.exit("Todas las vueltas tienen tramos superpuestos. Prueba otra zona.")
    print("\nMejores vueltas:")
    for i, (sc, P, nm, g, ciclo) in enumerate(unicos[:5], 1):
        calles = []
        for ci, _ in ciclo:
            n = attr_cadena[ci][0]
            if not calles or calles[-1] != n:
                calles.append(n)
        print("  %d) %4.0f m, %d manzanas, %d esquinas, puntaje %.2f: %s" % (i, P, nm, g, sc, " -> ".join(calles)))

    sc, P, nm, g, ciclo = unicos[a.elegir - 1]
    # recorrer en sentido antihorario (como esperan los drivelines de STK)
    pts_nodos, attrs = [], []
    for ci, cs in ciclo:
        c = cadenas[ci] if cs == 1 else cadenas[ci][::-1]
        for n in c[:-1]:
            pts_nodos.append(n); attrs.append(attr_cadena[ci])
    if area(nodos, pts_nodos) < 0:
        pts_nodos.reverse(); attrs = attrs[::-1]
        attrs = attrs[1:] + attrs[:1]  # el atributo describe el tramo que sale de cada punto
    # calles transversales en cada esquina de la vuelta (hasta 30 m)
    vec = defaultdict(set)
    for e in aristas:
        x, y = tuple(e)
        vec[x].add(y); vec[y].add(x)
    cruces = []
    N = len(pts_nodos)
    for idx, n in enumerate(pts_nodos):
        prev, nxt = pts_nodos[idx - 1], pts_nodos[(idx + 1) % N]
        for b in vec[n]:
            if b in (prev, nxt):
                continue
            camino, dist = [n, b], math.dist(nodos[n][:2], nodos[b][:2])
            while dist < 30:
                sig = [c for c in vec[camino[-1]] if c != camino[-2]]
                if len(sig) != 1:
                    break
                dist += math.dist(nodos[camino[-1]][:2], nodos[sig[0]][:2]); camino.append(sig[0])
            # dirección: punto a ~8 m (o el primero)
            ref, acc = camino[1], 0.0
            for u, v in zip(camino, camino[1:]):
                acc += math.dist(nodos[u][:2], nodos[v][:2]); ref = v
                if acc >= 8:
                    break
            dx, dy = nodos[ref][0] - nodos[n][0], nodos[ref][1] - nodos[n][1]
            L = math.hypot(dx, dy) or 1.0
            fin = camino[-1]
            at = aristas[frozenset((n, b))]
            cruces.append({"i": idx, "dx": round(dx / L, 4), "dy": round(dy / L, 4),
                           "largo": round(min(dist, 30.0), 1), "fin": fin,
                           "calle": at[0], "via": at[1], "pavimento": at[2]})
    pedir = [(nodos[n][2], nodos[n][3]) for n in pts_nodos] + [(nodos[c["fin"]][2], nodos[c["fin"]][3]) for c in cruces]
    todas_alt = elevaciones(pedir)
    alt, alt_cruces = todas_alt[:len(pts_nodos)], todas_alt[len(pts_nodos):]
    z0 = min(alt)
    for c, z in zip(cruces, alt_cruces):
        c["z_fin"] = round(z - z0, 2); del c["fin"]
    salida = {
        "centro_latlon": centro,
        "perimetro_m": round(P, 1),
        "puntos": [{"x": round(nodos[n][0], 2), "y": round(nodos[n][1], 2), "z": round(z - z0, 2),
                    "lat": nodos[n][2], "lon": nodos[n][3],
                    "calle": at[0], "via": at[1], "pavimento": at[2]}
                   for n, at, z in zip(pts_nodos, attrs, alt)],
        "cruces": cruces,
        "fuente": "© OpenStreetMap contributors (ODbL); elevación: Open-Meteo / Copernicus DEM",
    }
    json.dump(salida, open(a.salida, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("\nElegida la opción %d (%.0f m). Desnivel: %.1f m. %d calles transversales. Guardada en %s"
          % (a.elegir, P, max(alt) - z0, len(cruces), a.salida))


if __name__ == "__main__":
    main()
