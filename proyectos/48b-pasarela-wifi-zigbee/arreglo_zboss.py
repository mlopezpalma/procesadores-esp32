"""Corrige el nombre de una biblioteca de Zigbee al enlazar en ESP32,
S2, S3 y C3.

pioarduino-build.py del núcleo 3.3.13 (en
framework-arduinoespressif32-libs/<chip>/, bloque «zigbee libs») añade
«-libzboss_port.remote», que el enlazador lee como la biblioteca
«ibzboss_port.remote» y no encuentra; la buena es
libzboss_port.remote.a.
"""
Import("env")  # noqa: F821  (lo inyecta SCons)

MALO, BUENO = "-libzboss_port.remote", "-lzboss_port.remote"
libs = list(env.get("LIBS", []))  # noqa: F821
if MALO in [str(x) for x in libs]:
    buenas = [x for x in libs if str(x) != MALO] + [BUENO]
    env.Replace(LIBS=buenas)  # noqa: F821
    print(f"arreglo_zboss: {MALO} -> {BUENO}")
