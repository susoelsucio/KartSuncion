# Bibliotecas de terceros incluidas en las descargas

Las versiones para descargar de KartSuncion traen, junto al juego, algunas bibliotecas de
software libre para que funcione sin instalar nada. Ninguna fue modificada. Todas tienen
licencias libres compatibles con la GPL v3 del juego (LGPL, GPL, MIT, BSD, zlib, Apache 2.0,
ISC, FreeType, OFL…); el texto de cada licencia viene con el código fuente de cada proyecto.

## Linux (`lib/`)

Copias sin cambios de los paquetes de **Ubuntu 24.04** con los que se compiló el juego:
SDL2, OpenAL Soft, libvorbis, libogg, FreeType, HarfBuzz, Graphite2, libpng, libjpeg-turbo,
SQLite, curl, OpenSSL, GnuTLS, Nettle, GMP, libtasn1, libidn2, libunistring, libpsl,
nghttp2, brotli, zstd, bzip2, libssh, librtmp, Kerberos (MIT krb5), Cyrus SASL, OpenLDAP,
keyutils, com_err, BlueZ (libbluetooth), sndio, libstdc++ y libgcc (GCC).

Código fuente de cada una: <https://launchpad.net/ubuntu/noble> (buscar el nombre del paquete)
o con `apt source <paquete>` en Ubuntu 24.04.

## Windows y macOS

Las bibliotecas precompiladas oficiales del proyecto SuperTuxKart, las mismas que usan sus
propias versiones: <https://github.com/supertuxkart/dependencies> (código fuente y scripts de
compilación en ese repositorio). En Windows además van `libc++.dll` y `libunwind.dll` de
**llvm-mingw** (<https://github.com/mstorsjo/llvm-mingw>, licencia Apache 2.0 con excepción
LLVM).

## Pedido del código fuente

Si alguno de estos enlaces deja de funcionar, se puede pedir el código fuente exacto de
cualquiera de estas bibliotecas abriendo un *issue* en
<https://github.com/susoelsucio/KartSuncion/issues>, durante al menos tres años desde cada
versión publicada.
