#!/usr/bin/env python3
"""
KartSuncion - Pasa la traducción española del juego al castellano paraguayo.

Uso: python3 paraguayizar_po.py RUTA/stk-code/data/po/es.po

1) Pasada automática sobre todos los textos: voseo (elegí, apretá, tenés,
   podés...) y vocabulario de acá (auto, manejar, estacionar, computadora).
2) Textos clave reescritos a mano, con humor y algo de jopará.
El original queda en es.po.original (se usa siempre como base).
"""
import os, re, shutil, sys

# ---- 1) voseo y vocabulario (palabra completa; se respeta la mayúscula inicial)
# Imperativos que se escriben igual que la 3ª persona ("el juego guarda"): solo al
# principio de una frase (inicio, tras . ! ? ¡ ¿ : o salto de línea).
INICIO = {
    "elige": "elegí", "selecciona": "seleccioná", "pulsa": "apretá", "presiona": "apretá",
    "haz": "hacé", "introduce": "ingresá", "sigue": "seguí", "intenta": "intentá", "usa": "usá",
    "utiliza": "usá", "prueba": "probá", "escribe": "escribí", "conduce": "manejá", "juega": "jugá",
    "recoge": "agarrá", "toma": "agarrá", "elimina": "borrá", "borra": "borrá",
    "añade": "agregá", "agrega": "agregá", "cambia": "cambiá", "comprueba": "fijate si", "mira": "mirá",
    "espera": "esperá", "vuelve": "volvé", "regresa": "volvé", "acepta": "aceptá", "cancela": "cancelá",
    "guarda": "guardá", "abre": "abrí", "cierra": "cerrá", "dispara": "disparale",
    "evita": "evitá", "salta": "saltá", "frena": "frená", "acelera": "acelerá", "gira": "doblá",
    "conecta": "conectá", "desbloquea": "desbloqueá", "completa": "completá", "gana": "ganá",
    "recuerda": "acordate", "pon": "poné", "ten": "tené", "sal": "salí", "ve": "andá", "ven": "vení",
    "di": "decí", "lanza": "tirá", "coge": "agarrá",
}
# Formas inequívocas: en cualquier lugar
SIEMPRE = {
    "inténtalo": "intentalo", "asegúrate": "asegurate", "fíjate": "fijate", "imagínate": "imaginate",
    "lánzalo": "tiralo", "úsalo": "usalo", "selecciónalo": "seleccionalo", "únete": "unite",
    "tienes": "tenés", "puedes": "podés", "quieres": "querés", "eres": "sos", "sabes": "sabés",
    "necesitas": "necesitás", "debes": "tenés que", "ganas": "ganás", "pierdes": "perdés",
    "conduces": "manejás", "juegas": "jugás", "llegas": "llegás", "sueltas": "soltás",
    "mantienes": "mantenés", "consigues": "conseguís", "recoges": "agarrás",
    "tú": "vos", "contigo": "con vos",
    "vosotros": "ustedes", "vuestro": "su", "vuestra": "su", "vuestros": "sus", "vuestras": "sus",
    "coche": "auto", "coches": "autos", "conducir": "manejar", "conduciendo": "manejando",
    "aparcar": "estacionar", "móvil": "celular", "coger": "agarrar", "cogiendo": "agarrando",
    "circuito": "recorrido", "circuitos": "recorridos",
    "plátano": "mango", "plátanos": "mangos", "banana": "mango", "bananas": "mangos",
    "chicle": "barrera de tránsito", "nitro": "tereré", "nitroso": "tereré",
}
FRASES = [("el ordenador", "la computadora"), ("del ordenador", "de la computadora"),
          ("un ordenador", "una computadora"), ("los ordenadores", "las computadoras"),
          ("ordenador", "computadora"), ("para ti", "para vos"), ("a ti", "a vos")]
REEMPLAZOS = SIEMPRE  # compatibilidad

# ---- 2) textos clave (msgid exacto -> texto paraguayo)
A_MANO = {
    "Singleplayer": "Jugá solo",
    "Splitscreen Multiplayer": "Con los amigos (pantalla partida)",
    "Options": "Opciones",
    "Help": "Ayuda, che",
    "Quit": "Me voy, chau",
    "About": "Sobre KartSuncion",
    "High Scores": "Los más capos",
    "Race Setup": "Armá la carrera",
    "Select a difficulty": "¿Qué tan bravo querés que sea?",
    "Novice": "Primerizo",
    "Intermediate": "Vai vai",
    "Expert": "Bravo",
    "SuperTux": "Chofer de colectivo",
    "Select a game mode": "Elegí el modo, che",
    "Normal Race": "Carrera",
    "All blows allowed, so catch weapons and make clever use of them!":
        "Vale todo: agarrá las cositas y usalas con viveza, nde.",
    "Time Trial": "Contrarreloj",
    "Contains no powerups, so only your driving skills matter!":
        "Sin cositas: acá solo vale tu muñeca al volante.",
    "Follow the Leader": "Seguí al líder",
    "Keep up with the leader kart but don't overtake it!":
        "Pegate al líder pero no lo pases, ¿oíste?",
    "Ready!": "¡Atento!",
    "Set!": "¡Ya casi!",
    "Go!": "¡Jaha!",
    "Paused": "En pausa (tomate un tereré)",
    "Restart Race": "Arrancá de nuevo",
    "Exit Race": "Me rindo",
    "Select a track": "¿Por dónde vamos?",
    "Choose a Kart": "Elegí tu vehículo",
    "Loading": "Cargando... paciencia, que no es el colectivo",
    "Start Race": "¡Arrancamos!",
    "Start race": "¡Arrancamos!",
    "Back": "Atrás",
    "Grand Prix": "Gran Premio",
    "You finished the race!": "¡Llegaste! Y sin caerte en un bache, mirá vos.",
    "You won the race!": "¡Ganaste, che! ¡Sos un crack!",
    "You finished the race in rank %d!": "Llegaste en el puesto %d. Y bueno, peor es nada.",
    "Final lap!": "¡Última vuelta, ndera'éi!",
    "WRONG WAY!": "¡A CONTRAMANO! (como las motos)",
    "Press any key...": "Apretá cualquier tecla...",
    "The rescue key (button) is very useful.":
        "¿Te caíste en un raudal? Apretá la tecla de rescate y listo.",
    "Number of laps": "Cantidad de vueltas",
    "Number of AI karts": "Cantidad de rivales",
    "Laps": "Vueltas",
}


def tokenizar(texto):
    for a, b in FRASES:
        texto = re.sub(r"\b%s\b" % a, b, texto)
        texto = re.sub(r"\b%s\b" % a.capitalize(), b.capitalize(), texto)

    def cambiar(m):
        p = m.group(0)
        antes = texto[:m.start()].rstrip(" ")
        inicio = (antes == "" or antes == '"' or antes[-1] in ".!?¡¿:" or antes.endswith("\\n"))
        nuevo = SIEMPRE.get(p.lower())
        if nuevo is None and inicio:
            nuevo = INICIO.get(p.lower())
        if nuevo is None:
            return p
        if p[0].isupper():
            nuevo = nuevo[0].upper() + nuevo[1:]
        return nuevo
    return re.sub(r"[A-Za-zÁÉÍÓÚáéíóúÑñÜü]+", cambiar, texto)


def unescape(s):
    return s.encode("utf-8").decode("unicode_escape").encode("latin-1").decode("utf-8")


def main():
    ruta = sys.argv[1]
    orig = ruta + ".original"
    if not os.path.exists(orig):
        shutil.copy(ruta, orig)
    lineas = open(orig, encoding="utf-8").read().split("\n")
    salida, i = [], 0
    msgid_actual, cambiados, a_mano = None, 0, 0
    while i < len(lineas):
        ln = lineas[i]
        if ln.startswith("msgid "):
            partes = [ln[6:]]
            j = i + 1
            while j < len(lineas) and lineas[j].startswith('"'):
                partes.append(lineas[j]); j += 1
            msgid_actual = "".join(p.strip()[1:-1] for p in partes)
            salida.extend(lineas[i:j]); i = j
            continue
        if ln.startswith("msgstr"):
            cab, resto = ln.split(" ", 1)
            partes = [resto]
            j = i + 1
            while j < len(lineas) and lineas[j].startswith('"'):
                partes.append(lineas[j]); j += 1
            if msgid_actual in A_MANO and cab == "msgstr":
                txt = A_MANO[msgid_actual].replace("\\", "\\\\").replace('"', '\\"')
                salida.append('%s "%s"' % (cab, txt)); a_mano += 1
            elif msgid_actual:  # no tocar la cabecera (msgid "")
                nuevas = [tokenizar(p) for p in partes]
                if nuevas != partes:
                    cambiados += 1
                salida.append("%s %s" % (cab, nuevas[0])); salida.extend(nuevas[1:])
            else:
                salida.extend(lineas[i:j])
            i = j
            continue
        salida.append(ln); i += 1
    open(ruta, "w", encoding="utf-8").write("\n".join(salida))
    print("PO: %d textos con voseo/vocabulario, %d reescritos a mano" % (cambiados, a_mano))


if __name__ == "__main__":
    main()
