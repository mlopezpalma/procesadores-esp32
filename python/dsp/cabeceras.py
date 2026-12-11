"""Generador de cabeceras C++ con coeficientes de filtros (capítulos 64
y 65). Cada filtro se escribe dos veces: en float y en coma fija (Q15
para los FIR; Q14 para los biquads, porque |a1| puede valer casi 2).

Uso desde la línea de órdenes (carpeta repo/python):
    python -m dsp.cabeceras 64a     # regenera src/coef_filtros.h de 64a
    python -m dsp.cabeceras todas   # todas las cabeceras del libro
Las pruebas comprueban que las cabeceras del repositorio coinciden con
lo que genera este programa.
"""
from __future__ import annotations

import sys
import textwrap
from pathlib import Path

import numpy as np

from . import diseno, ponderacion

REPO = Path(__file__).resolve().parents[2]


def _lista(valores, fmt, por_linea=6, sangria="    ") -> str:
    trozos = [fmt(v) for v in valores]
    lineas = [", ".join(trozos[i:i + por_linea])
              for i in range(0, len(trozos), por_linea)]
    return (",\n" + sangria).join(lineas)


def _com(texto: str) -> str:
    """Comentario C++ partido en líneas de 72 caracteres como mucho."""
    return "\n".join("// " + l for l in textwrap.wrap(texto, 69)) + "\n"


def _f(v: float) -> str:
    return f"{v: .8e}f"


def fir(nombre: str, h, comentario: str) -> str:
    h = np.asarray(h, dtype=float)
    q = diseno.a_q15(h)
    n = f"{nombre}_N"
    return (_com(comentario)
            + f"constexpr int {n} = {len(h)};\n"
            + f"alignas(16) const float {nombre}_F32[{n}] = {{\n"
            + f"    {_lista(h, _f, 3)}}};\n"
            + f"const int16_t {nombre}_Q15[{n}] = {{\n"
            + f"    {_lista(q, lambda v: f'{int(v):6d}', 8)}}};\n")


def _fila(fila, fmt) -> str:
    """Una sección: b0 b1 b2 en una línea y a1 a2 en la siguiente."""
    return ("    {" + ", ".join(fmt(v) for v in fila[:3]) + ",\n     "
            + ", ".join(fmt(v) for v in fila[3:]) + "}")


def sos(nombre: str, s, comentario: str, con_q14: bool = True) -> str:
    s = np.asarray(s, dtype=float)[:, [0, 1, 2, 4, 5]]
    n = f"{nombre}_SECCIONES"
    texto = (_com(comentario)
             + "// Cada fila: b0, b1, b2, a1, a2 (a0 = 1).\n"
             + f"constexpr int {n} = {len(s)};\n"
             + f"const float {nombre}_F32[{n}][5] = {{\n"
             + ",\n".join(_fila(f, _f) for f in s) + "};\n")
    if con_q14:
        q = diseno.a_q14(np.insert(s, 3, 1.0, axis=1))
        texto += (f"const int16_t {nombre}_Q14[{n}][5] = {{\n"
                  + ",\n".join(_fila(f, lambda v: f"{int(v):6d}")
                                for f in q) + "};\n")
    return texto


def archivo(descripcion: str, bloques: list[str]) -> str:
    cab = (_com(descripcion) +
           "// ARCHIVO GENERADO por python -m dsp.cabeceras: no lo edites a\n"
           "// mano; cambia el diseño en repo/python/dsp/cabeceras.py.\n"
           "#pragma once\n#include <stdint.h>\n\n")
    return cab + "\n".join(bloques)


# ----------------------------------------------------------------------
# Los filtros de cada proyecto. fs y especificaciones, aquí y en el texto.
FS_BANCO = 16000.0          # 64a y 64b: el ejemplo de diseño del capítulo
FS_SENSOR = 1000.0          # 64c y 64e: ADC o IMU a 1 kHz
FS_AUDIO = 48000.0          # 65a…65d: cadena de audio


def cab_64a() -> str:
    _, h = diseno.minimo_remez(3000, 4000, FS_BANCO, 0.1, 60)
    hv = diseno.fir_ventana(31, 3500, FS_BANCO, "hamming")
    s = diseno.iir_sos("butter", 4, 3500, FS_BANCO)
    c = diseno.iir_sos("cheby1", 4, 3500, FS_BANCO, rizado_db=0.5)
    return archivo("Coeficientes del banco de filtros 64a (fs = 16 kHz).", [
        fir("FIR_REMEZ", h, "Paso bajo de Parks-McClellan: paso 0-3 kHz "
            "(0,1 dB), rechazo desde 4 kHz (60 dB)"),
        fir("FIR_HAMMING", hv, "Paso bajo por ventana de Hamming, 31 "
            "coeficientes, corte a 3,5 kHz"),
        sos("SOS_BUTTER", s, "Butterworth de orden 4, corte a 3,5 kHz"),
        sos("SOS_CHEBY", c, "Chebyshev I de orden 4, 0,5 dB de rizado, "
            "3,5 kHz")])


def cab_64b() -> str:
    h48 = diseno.fir_remez(48, 3000, 4000, FS_BANCO,
                           peso_rechazo=0.0115 / 0.001)
    s = diseno.iir_sos("butter", 4, 3500, FS_BANCO)
    return archivo("Coeficientes de la medida de ciclos 64b "
                   "(fs = 16 kHz).", [
        fir("FIR_REMEZ48", h48, "Paso bajo de Parks-McClellan de 48 "
            "coeficientes (múltiplo de 4, como pide ESP-DSP en el S3): "
            "paso 0-3 kHz, rechazo desde 4 kHz"),
        sos("SOS_BUTTER", s, "Butterworth de orden 4, corte a 3,5 kHz")])


def cab_64c() -> str:
    s = diseno.iir_sos("butter", 2, 50, FS_SENSOR)
    h = diseno.fir_ventana(51, 50, FS_SENSOR, "hamming")
    return archivo("Coeficientes del barrido DAC-ADC 64c (fs = 1 kHz).", [
        fir("FIR_50", h, "Paso bajo por ventana de Hamming, 51 coef., "
            "50 Hz"),
        sos("SOS_50", s, "Butterworth de orden 2, corte a 50 Hz")])


FS_HX711 = 80.0             # 64d: HX711 con RATE a 1 (80 muestras/s)


def cab_64d() -> str:
    n50 = diseno.biquad_rbj("notch", 30, FS_HX711, q=5)
    n60 = diseno.biquad_rbj("notch", 20, FS_HX711, q=5)
    pb = diseno.iir_sos("butter", 4, 3, FS_HX711)
    return archivo("Coeficientes de la célula de carga 64d (HX711 a "
                   "80 muestras/s).", [
        sos("SOS_NOTCH_RED50", n50[None, :], "Notch de 30 Hz, Q = 5: "
            "los 50 Hz de la red aparecen en |50 - 80| = 30 Hz"),
        sos("SOS_NOTCH_RED60", n60[None, :], "Notch de 20 Hz, Q = 5: "
            "los 60 Hz aparecen en |60 - 80| = 20 Hz"),
        sos("SOS_DIEZMA", pb, "Butterworth de orden 4 a 3 Hz: "
            "antialiasing antes de diezmar por 8 (80 -> 10 Hz)")])


def cab_64e() -> str:
    h = diseno.fir_ventana(41, 15, FS_SENSOR, "hamming")
    s = diseno.iir_sos("butter", 2, 15, FS_SENSOR)
    return archivo("Coeficientes del suavizado del acelerómetro 64e "
                   "(fs = 1 kHz).", [
        fir("FIR_ACEL", h, "Paso bajo por ventana de Hamming, 41 coef., "
            "15 Hz"),
        sos("SOS_ACEL", s, "Butterworth de orden 2 a 15 Hz")])


def cab_65() -> str:
    pa = diseno.biquad_rbj("paso_alto", 80, FS_AUDIO, q=0.7071)
    notch = diseno.biquad_rbj("notch", 50, FS_AUDIO, q=30)
    a = ponderacion.sos_ponderacion_a(FS_AUDIO)
    return archivo("Filtros fijos del audio del capítulo 65 "
                   "(fs = 48 kHz). El ecualizador se calcula en la "
                   "placa con las fórmulas del Audio EQ Cookbook.", [
        sos("SOS_PASO_ALTO", pa[None, :], "Paso alto de 80 Hz, Q = 0,7071 "
            "(Audio EQ Cookbook)"),
        sos("SOS_ZUMBIDO", notch[None, :], "Notch de 50 Hz, Q = 30, "
            "contra el zumbido de la red"),
        sos("SOS_PONDERACION_A", a, "Ponderación A de IEC 61672-1:2013 "
            "por transformación bilineal", con_q14=False)])


DESTINOS = {
    "64a": ("proyectos/64a-filtros-fir-iir/src/coef_filtros.h", cab_64a),
    "64b": ("proyectos/64b-esp-dsp-ciclos/src/coef_filtros.h", cab_64b),
    "64c": ("proyectos/64c-barrido-dac-adc/src/coef_filtros.h", cab_64c),
    "64d": ("proyectos/64d-notch-celula-carga/src/coef_filtros.h", cab_64d),
    "64e": ("proyectos/64e-suavizado-acelerometro/src/coef_filtros.h",
            cab_64e),
    "65": ("lib/dsp_libro/src/coef_audio.h", cab_65),
}


def escribir(clave: str) -> Path:
    ruta, f = DESTINOS[clave]
    destino = REPO / ruta
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(f(), encoding="utf-8")
    return destino


def main(args: list[str]) -> int:
    claves = list(DESTINOS) if not args or args[0] == "todas" else args
    for c in claves:
        print(escribir(c).relative_to(REPO))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
