/*
 * KartSuncion - lanzador para Linux (GPL v3).
 *
 * Es un programa compilado y no un script para que el explorador de archivos lo ejecute con
 * doble clic (a los scripts los abre como texto). Hace lo mismo que hacía el script:
 *   - usa los datos y las bibliotecas de su propia carpeta (vaya donde vaya la carpeta);
 *   - deja el juego en el menú de aplicaciones del usuario (~/.local/share/applications),
 *     y actualiza la entrada si la carpeta se movió;
 *   - arranca bin/kartsuncion-bin con los mismos argumentos.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <limits.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

static void crear_carpetas(const char *ruta) {
    char tmp[PATH_MAX * 2];
    snprintf(tmp, sizeof tmp, "%s", ruta);
    for (char *p = tmp + 1; *p; p++) {
        if (*p == '/') { *p = 0; mkdir(tmp, 0755); *p = '/'; }
    }
    mkdir(tmp, 0755);
}

static void entrada_de_menu(const char *dir) {
    const char *home = getenv("HOME");
    if (!home || !*home) return;
    char carpeta[PATH_MAX * 2], archivo[PATH_MAX * 3], nuevo[PATH_MAX * 3], viejo[PATH_MAX * 3] = "";
    const char *xdg = getenv("XDG_DATA_HOME");
    if (xdg && *xdg) snprintf(carpeta, sizeof carpeta, "%s/applications", xdg);
    else snprintf(carpeta, sizeof carpeta, "%s/.local/share/applications", home);
    snprintf(archivo, sizeof archivo, "%s/kartsuncion.desktop", carpeta);
    snprintf(nuevo, sizeof nuevo,
             "[Desktop Entry]\n"
             "Type=Application\n"
             "Name=KartSuncion\n"
             "Comment=Juego de carreras: ¡sobreviví al tráfico de Asunción!\n"
             "Exec=\"%s/kartsuncion\"\n"
             "Icon=%s/kartsuncion.png\n"
             "Terminal=false\n"
             "Categories=Game;ArcadeGame;\n", dir, dir);
    FILE *f = fopen(archivo, "r");
    if (f) { size_t n = fread(viejo, 1, sizeof viejo - 1, f); viejo[n] = 0; fclose(f); }
    if (strcmp(viejo, nuevo) == 0) return;
    crear_carpetas(carpeta);
    f = fopen(archivo, "w");
    if (!f) return;
    fputs(nuevo, f);
    fclose(f);
}

int main(int argc, char **argv) {
    (void)argc;
    char exe[PATH_MAX], dir[PATH_MAX], tmp[PATH_MAX * 2], bin[PATH_MAX * 2];
    ssize_t n = readlink("/proc/self/exe", exe, sizeof exe - 1);
    if (n <= 0) { perror("KartSuncion: no encuentro mi carpeta"); return 1; }
    exe[n] = 0;
    snprintf(dir, sizeof dir, "%s", exe);
    char *barra = strrchr(dir, '/');
    if (barra) *barra = 0;

    const char *ld = getenv("LD_LIBRARY_PATH");
    if (ld && *ld) snprintf(tmp, sizeof tmp, "%s/lib:%s", dir, ld);
    else snprintf(tmp, sizeof tmp, "%s/lib", dir);
    setenv("LD_LIBRARY_PATH", tmp, 1);
    setenv("SUPERTUXKART_DATADIR", dir, 1);
    snprintf(tmp, sizeof tmp, "%s/assets", dir);
    setenv("SUPERTUXKART_ASSETS_DIR", tmp, 1);

    entrada_de_menu(dir);

    if (chdir(dir) != 0) { perror("KartSuncion"); return 1; }
    snprintf(bin, sizeof bin, "%s/bin/kartsuncion-bin", dir);
    argv[0] = bin;
    execv(bin, argv);
    fprintf(stderr, "KartSuncion: no pude arrancar %s: %s\n", bin, strerror(errno));
    return 1;
}
