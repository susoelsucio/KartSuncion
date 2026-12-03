# KartSuncion

**Juego de carreras paraguayo: ¡sobreviví al tráfico de Asunción!**

Raudales que te arrastran, lomadas sin pintar, colectivos, motos a contramano, motocarros,
perros que se cruzan, baches, una tormenta tropical que llega en mitad de la carrera… y el
Mercado 4 convertido en un circuito de juguete. Turbo de tereré, chipa gigante, mangos en el
asfalto y barreras de tránsito.

KartSuncion es **software libre y gratuito**, basado en
[SuperTuxKart](https://supertuxkart.net).

[![Tráiler de KartSuncion en YouTube](https://img.youtube.com/vi/eBu3blk-1UA/maxresdefault.jpg)](https://youtu.be/eBu3blk-1UA)

**▶ [Ver el tráiler en YouTube](https://youtu.be/eBu3blk-1UA)** · El vídeo también se puede bajar
desde la [versión 1.2.0](https://github.com/susoelsucio/KartSuncion/releases/tag/v1.2.0).

## Contenido

- **6 pistas:** Villa Morra, Villa Morra de noche, Mariscal López, Eusebio Ayala, La Costanera y
  Mercado 4. Las calles salen de mapas reales de OpenStreetMap; todo lo demás es inventado.
- **5 choferes con su vehículo:** Kapi'yva y Mari (Mitã), Ña Rosa (Karumbé), Juancito (Mbarete) y
  Don Toto (Colectivo).
- **Modos:** carrera, contrarreloj, seguí al líder y Gran Premio de Asunción.
- Textos en castellano paraguayo. Sin conexión a internet, sin publicidad y sin datos personales.

## Compilar y jugar (Linux)

```bash
scripts/01_instalar_dependencias.sh   # paquetes necesarios (pide contraseña de administrador)
scripts/00_preparar_recursos.sh       # baja los recursos de SuperTuxKart y agrega los de KartSuncion
scripts/02_compilar.sh                # compila el motor
scripts/jugar.sh                      # ¡a jugar!
```

Teclas: flechas para manejar, **Espacio** para usar el ítem, **N** para el turbo, **V** para
derrapar, **B** para mirar atrás, **Retroceso** para volver a la calle y **Esc** para la pausa.

## Estructura del repositorio

| Carpeta | Qué hay |
|---|---|
| `stk-code/` | Motor del juego: SuperTuxKart con los cambios de KartSuncion |
| `recursos/` | Recursos propios: pistas `asu_*`, vehículos y choferes, ítems y texturas |
| `scripts/` | Todo el proceso automatizado: pistas desde OpenStreetMap, vehículos, ítems, texturas, miniaturas |
| `osm_data/` | Recorridos y zonas descargados de OpenStreetMap |
| `docs/` | Aviso legal y notas del proyecto |
| `logo/` | Logo del juego |

### Regenerar una pista

```bash
python3 scripts/descargar_zona.py LAT LON 750 osm_data/zona_X.json
python3 -I scripts/osm_vuelta.py osm_data/zona_X.json osm_data/vuelta_X.json --calle "Nombre de la avenida"
scripts/03_generar_pista.sh osm_data/vuelta_X.json asu_X "Nombre visible"
# de noche:      EXTRA_ARGS="--noche --raudales 0" scripts/03_generar_pista.sh ...
# junto al río:  EXTRA_ARGS="--rio Costanera --rio-dir 0,1" scripts/03_generar_pista.sh ...
scripts/04_generar_mercado.sh          # Mercado 4
scripts/05_regenerar_todo.sh           # todas
```

Hace falta Blender 4.0 con el exportador de SuperTuxKart (`stk-blender/`) y Python 3 con Pillow.

## Licencias

- **Código** (motor y scripts): [GNU GPL v3 o posterior](LICENSE), igual que SuperTuxKart.
- **Recursos propios de KartSuncion** (pistas, vehículos, ítems, texturas, íconos):
  [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.es).
- **Recursos de SuperTuxKart** (música, sonidos, texturas, fuentes…): conservan sus licencias
  originales (CC BY-SA, CC BY, CC0, GPL, OFL, dominio público), detalladas en los `licenses.txt`
  de SuperTuxKart.
- **Mapas:** © colaboradores de OpenStreetMap, bajo la ODbL.

Créditos completos, autor por autor: **[CREDITS.md](CREDITS.md)**.

## Aviso legal

KartSuncion es un **fan-game gratuito, satírico y sin ánimo de lucro**, derivado de
SuperTuxKart. No se vende, no tiene publicidad ni compras, y no recoge datos de nadie.

- **No es un producto oficial de SuperTuxKart** ni está respaldado por su equipo.
- Todos los personajes, negocios, bancos, aplicaciones, vehículos y situaciones son
  **ficticios** y humorísticos. No representan a ninguna persona, empresa, marca ni comercio
  real, y no existe relación, patrocinio ni respaldo de ninguna marca comercial ni de ningún
  organismo público.
- Las calles se inspiran en mapas reales, pero edificios, carteles y todo lo que pasa en ellas
  es inventado.
- Se ofrece "tal cual", sin garantía de ningún tipo (GPL v3, sección 15).
- **Es un videojuego:** en la vida real respetá las normas de tránsito y no cruces raudales.

Texto completo: [docs/AVISO_LEGAL.md](docs/AVISO_LEGAL.md).
