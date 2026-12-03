# Créditos y licencias de KartSuncion

KartSuncion es un juego libre y gratuito, hecho por **susoelsucio** a partir de
[SuperTuxKart](https://supertuxkart.net). Sin el trabajo del equipo de SuperTuxKart y de sus
cientos de colaboradores, este juego no existiría. **Gracias.**

## 1. Código

| Qué | Autores | Licencia |
|---|---|---|
| Motor del juego (`stk-code/`) | Equipo y colaboradores de SuperTuxKart (lista completa en `stk-code/data/CREDITS`) | GNU GPL v3 o posterior |
| Cambios de KartSuncion al motor (raudales, lomadas, tormenta, cámara, choques, atropellos, faros, menús…) | susoelsucio | GNU GPL v3 o posterior |
| Scripts de generación (`scripts/`) | susoelsucio | GNU GPL v3 o posterior (`LICENSE`) |
| Bibliotecas incluidas en el motor (Irrlicht, Bullet, AngelScript, ENet, tinygettext, libsquish, MCPP, SheenBidi, mojoAL, wiiuse…) | Sus respectivos autores | Licencias libres compatibles con la GPL (ver cada carpeta en `stk-code/lib/`) |
| Exportador de Blender (`stk-blender/`) | Equipo de SuperTuxKart | GNU GPL |

## 2. Recursos propios de KartSuncion (nuevos)

Todos estos recursos se **generaron con los scripts de `scripts/`** (código propio, sin copiar
imágenes ni modelos de terceros) y se publican bajo
**[Creative Commons Atribución-CompartirIgual 4.0 (CC BY-SA 4.0)](https://creativecommons.org/licenses/by-sa/4.0/deed.es)**,
© susoelsucio:

- Pistas `asu_*`: Villa Morra, Villa Morra de noche, Mariscal López, Eusebio Ayala, La Costanera y
  Mercado 4 (mallas, texturas de fachadas, carteles, negocios, tráfico, peatones, perros,
  motocarros, faroles y miniaturas).
- Vehículos y choferes `gtasu_*`: Mitã, Karumbé, Mbarete y Colectivo; Kapi'yva, Mari, Ña Rosa,
  Juancito y Don Toto.
- Ítems: tereré, chipa gigante, mango y barrera de tránsito (`stk-assets/models/gtasu_*`).
- Íconos, fondo del menú, logo provisorio e íconos de la aplicación.
- Sonido del empedrado (sintetizado).
- Traducción al castellano paraguayo (`stk-code/data/po/es.po`), derivada de la traducción
  al español de SuperTuxKart (GPL).

**Logo:** dibujo generado por el autor con la herramienta de inteligencia artificial
**Google Gemini**; el cartel con el nombre se rehízo con `scripts/logo_corregir.py`.
Se publica bajo CC BY-SA 4.0 en la medida en que existan derechos sobre él.

**Asistencia de IA:** gran parte del código nuevo del motor, los scripts que generan los
vehículos, las pistas, las texturas y los íconos, y los textos del juego se escribieron con
ayuda del asistente de inteligencia artificial **Claude** (Anthropic), bajo la dirección del
autor.

## 3. Recursos de SuperTuxKart que usa el juego

KartSuncion reutiliza recursos de SuperTuxKart. Cada uno conserva su licencia original; el
detalle archivo por archivo está en los `licenses.txt` del repositorio de recursos de
SuperTuxKart (`stk-assets/licenses.txt`, `stk-assets/music/licenses.txt`,
`stk-assets/sfx/licenses.txt`, `stk-assets/textures/licenses.txt`,
`stk-assets/models/licenses.txt`). Los más visibles:

### Música

| Tema | Dónde suena | Autor | Licencia |
|---|---|---|---|
| SuperTuxKart Theme (`menutheme.ogg`) | Menús | Claude Werner (bollen) | CC BY-SA 3.0 |
| Hacienda | Villa Morra, Mariscal López, Eusebio Ayala, La Costanera | Claude Werner (bollen) | CC BY-SA 3.0 |
| West | Mercado 4 | Chris Leutwyler (Krobonil) | CC BY-SA 3.0 |
| Sky Vibe – High Frequency | Villa Morra de noche | Speedsound (modificado por Constantin Pelikan) | CC BY-SA 3.0 |
| Kart Grand Prix, Race Win Theme, Lose Theme | Eventos | Weirwood | CC BY-SA 3.0 |
| Win Theme | Eventos | Claude Werner (bollen) | CC BY-SA 3.0 |
| Race Summary | Resultados | Dundersylt | CC BY-SA 3.0+ |

### Sonidos (selección)

| Sonido | Autor | Licencia |
|---|---|---|
| `boing.ogg` (lomadas) | vrodge (freesound.org) | CC0 |
| `waterfall_loop_2.ogg` (raudales) | Leonard "VKProduktion" Graf (freesound.org) | CC0 |
| `WilhelmScream.ogg` | — | Dominio público |
| Resto de efectos (motores, choques, explosiones, lluvia…) | Varios, ver `stk-assets/sfx/licenses.txt` | CC0, CC BY, CC BY-SA, GPL o dominio público |

### Texturas, modelos y efectos

Cielos (`generic_lightblue_skybox_*`, `generic_dark_skybox_*`), empedrado
(`stktex_generic_cobbleStoneA*`), lluvia, partículas, árboles y plantas de la biblioteca, el
árbitro con el semáforo de largada y demás recursos de SuperTuxKart: autores y licencias en los
`licenses.txt` correspondientes (mayormente CC BY-SA y CC BY).

### Fuentes

Cantarell, Noto, SigmarOne y WenQuanYi Micro Hei: SIL Open Font License, GPL o Apache, según
`stk-code/data/ttf/LICENSE` y `stk-code/data/ttf/SIL Open Font License.txt`.

### Texturas fotográficas (desde la versión 1.1.0)

Grano de revoque, ladrillo, hormigón y chapa de **[Poly Haven](https://polyhaven.com)**, bajo
**CC0** (dominio público, no exige atribución; se acredita igual). Archivos originales en
`recursos_externos/polyhaven/`:

| Textura | Autor | Uso |
|---|---|---|
| White Stucco | Poly Haven | Revoque de fachadas y paredes |
| Worn Plaster Wall | Poly Haven | Manchas de humedad |
| Brick Wall 02 | Poly Haven | Ladrillo visto |
| Concrete Wall 008 | Poly Haven | Azoteas |
| Corrugated Iron | Poly Haven | Portones de chapa |
| Painted Metal Shutter | Poly Haven | Persianas de garajes y locales |

## 4. Datos de mapas y terreno

- Calles y trazados: **© colaboradores de OpenStreetMap**, bajo la
  [Open Database License (ODbL)](https://www.openstreetmap.org/copyright).
- Alturas del terreno: [Open-Meteo](https://open-meteo.com), a partir del **Copernicus DEM**
  (© DLR e.V. 2010-2014 y © Airbus Defence and Space GmbH 2014-2018, programa Copernicus de la
  Unión Europea).

## 5. Obligaciones al redistribuir

- El **código** (GPL v3): quien distribuya el juego debe ofrecer también el código fuente
  completo, bajo la misma licencia.
- Los **recursos CC BY-SA**: hay que mantener estos créditos y publicar las obras derivadas
  bajo la misma licencia.
- KartSuncion **no es un producto oficial de SuperTuxKart** ni está respaldado por su equipo.
