"""Del .tflite a la placa: descripción int8 (.npz) y cabecera C++.

Lee el archivo .tflite (un FlatBuffer) con las utilidades de
TensorFlow, recorre sus operaciones en orden y escribe:

1. un .npz con cada capa (tamaños, puntos cero, pesos, sesgos y
   multiplicadores en coma fija), que usan int8.py y las pruebas;
2. una cabecera C++ con tres cosas:
   - el .tflite entero como array alineado, para TensorFlow Lite Micro;
   - la misma red para red_int8.h;
   - unos vectores de prueba con la salida que dio TFLite en Python,
     para que la placa se compruebe a sí misma al arrancar.

Solo exportar_npz() necesita TensorFlow; cabecera() no.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from . import int8

ANCHO = 16  # bytes por línea en los arrays C


def _actividad(fused: int, cero: int) -> tuple[int, int]:
    """Límites del recorte para NONE (0) y RELU (1)."""
    if fused == 0:
        return -128, 127
    if fused == 1:
        return max(-128, cero), 127
    raise ValueError(f"activación fusionada {fused} no soportada")


def _relleno(ent: int, sal: int, k: int, paso: int) -> int:
    """ComputePaddingHeightWidth de TFLite: relleno arriba/izquierda."""
    total = (sal - 1) * paso + k - ent
    return max(total, 0) // 2


def exportar_npz(ruta_tflite: str | Path, ruta_npz: str | Path) -> None:
    from tensorflow.lite.python import schema_py_generated as esquema
    from tensorflow.lite.tools import flatbuffer_utils as fbu

    modelo = fbu.read_model(str(ruta_tflite))
    sub = modelo.subgraphs[0]
    codigos = {
        v: k
        for k, v in vars(esquema.BuiltinOperator).items()
        if not k.startswith("_")
    }
    tens = sub.tensors

    def datos(i, tipo):
        b = modelo.buffers[tens[i].buffer].data
        return np.frombuffer(bytes(b), tipo).reshape(tens[i].shape)

    def q(i):
        qq = tens[i].quantization
        return np.asarray(qq.scale,
                          np.float32), np.asarray(qq.zeroPoint)

    salida = {}
    capas = []
    for op in sub.operators:
        nombre = codigos[max(
            modelo.operatorCodes[op.opcodeIndex].builtinCode,
            modelo.operatorCodes[op.opcodeIndex].deprecatedBuiltinCode)]
        e, s = op.inputs[0], op.outputs[0]
        se, ze = q(e)
        ss, zs = q(s)
        forma_e = list(tens[e].shape)[1:]
        forma_s = list(tens[s].shape)[1:]
        while len(forma_e) < 3:
            forma_e = [1] + forma_e
        while len(forma_s) < 3:
            forma_s = [1] + forma_s
        c = dict(eh=forma_e[0],
                 ew=forma_e[1],
                 ec=forma_e[2],
                 sh=forma_s[0],
                 sw=forma_s[1],
                 sc=forma_s[2],
                 kh=1,
                 kw=1,
                 ph=1,
                 pw=1,
                 pad_h=0,
                 pad_w=0,
                 cero_ent=int(ze[0]),
                 cero_sal=int(zs[0]),
                 act_min=-128,
                 act_max=127)
        opc = op.builtinOptions
        if nombre in ("CONV_2D", "FULLY_CONNECTED"):
            w = datos(op.inputs[1], np.int8)
            b = datos(op.inputs[2], np.int32)
            sw, zw = q(op.inputs[1])
            assert np.all(zw == 0), "pesos no simétricos"
            reales = [
                float(se[0]) * float(x) / float(ss[0]) for x in sw
            ]
            mult, desp = zip(*(int8.cuantizar_multiplicador(r)
                               for r in reales))
            c["pesos"], c["sesgos"] = w.copy(), b.copy()
            c["mult"] = np.array(mult, np.int32)
            c["desp"] = np.array(desp, np.int8)
            c["act_min"], c["act_max"] = _actividad(
                opc.fusedActivationFunction, c["cero_sal"])
            if nombre == "CONV_2D":
                assert opc.dilationHFactor == opc.dilationWFactor == 1
                c.update(tipo=int8.CONV,
                         kh=w.shape[1],
                         kw=w.shape[2],
                         ph=opc.strideH,
                         pw=opc.strideW)
                c["pad_h"] = _relleno(c["eh"], c["sh"], c["kh"],
                                      c["ph"])
                c["pad_w"] = _relleno(c["ew"], c["sw"], c["kw"],
                                      c["pw"])
            else:
                c.update(tipo=int8.DENSA,
                         eh=1,
                         ew=1,
                         ec=w.shape[1],
                         sh=1,
                         sw=1,
                         sc=w.shape[0])
        elif nombre == "MAX_POOL_2D":
            assert opc.padding == 1, "solo relleno VALID"
            assert int(ze[0]) == int(zs[0]) and se[0] == ss[0]
            c.update(tipo=int8.MAXPOOL,
                     kh=opc.filterHeight,
                     kw=opc.filterWidth,
                     ph=opc.strideH,
                     pw=opc.strideW)
            c["act_min"], c["act_max"] = _actividad(
                opc.fusedActivationFunction, c["cero_sal"])
        elif nombre == "RESHAPE":
            c.update(tipo=int8.FORMA)
        else:
            raise ValueError(
                f"operación {nombre} no soportada por red_int8")
        capas.append(c)

    ent, sal = sub.inputs[0], sub.outputs[0]
    se, ze = q(ent)
    ss, zs = q(sal)
    salida.update(n_capas=len(capas),
                  esc_ent=se[0],
                  cero_ent=int(ze[0]),
                  esc_sal=ss[0],
                  cero_sal=int(zs[0]))
    for i, c in enumerate(capas):
        salida[f"c{i}_campos"] = np.array([c[k] for k in int8.CAMPOS],
                                          np.int64)
        for k in ("pesos", "sesgos", "mult", "desp"):
            if k in c:
                salida[f"c{i}_{k}"] = c[k]
    np.savez(ruta_npz, **salida)


# ----------------------------------------------------------- cabecera C
def _array(tipo: str, nombre: str, datos, alinear: bool = False) -> str:
    v = np.asarray(datos).ravel()
    lineas = [
        ", ".join(str(int(x)) for x in v[i:i + ANCHO])
        for i in range(0, len(v), ANCHO)
    ]
    al = "alignas(16) " if alinear else ""
    return (f"{al}static const {tipo} {nombre}[{len(v)}] = {{\n  " +
            ",\n  ".join(lineas) + "\n};\n")


def _flotante(x) -> str:
    return f"{float(np.float32(x)):.9g}f"


def cabecera(nombre: str,
             ruta_tflite: str | Path,
             ruta_npz: str | Path,
             pruebas_x,
             pruebas_y,
             ruta_h: str | Path,
             comentario: str,
             clases=None,
             etiquetas=None) -> None:
    """Escribe ruta_h con el modelo, la red y len(pruebas_x) pruebas.

    Si se dan, añade los nombres de las clases y la clase verdadera de
    cada prueba."""
    red = int8.Red(ruta_npz)
    tfl = Path(ruta_tflite).read_bytes()
    t = [
        f"// {Path(ruta_h).name} — GENERADO por "
        "python/tinyml/exportar.py; "
        "no se edita a mano.\n"
    ]
    t += [f"// {linea}\n" for linea in comentario.splitlines()]
    t += [
        "#pragma once\n#include <stdint.h>\n",
        "#include \"red_int8.h\"\n\n",
        f"// Modelo .tflite completo ({len(tfl)} bytes) "
        "para TFLite Micro.\n",
        _array("uint8_t", f"modelo_{nombre}",
               np.frombuffer(tfl, np.uint8), True),
        f"static const unsigned modelo_{nombre}_bytes = "
        f"{len(tfl)};\n\n",
        "// La misma red para red_int8.h.\n"
    ]
    filas = []
    for i, c in enumerate(red.capas):
        ptr = {}
        for k, tipo in (("pesos", "int8_t"), ("sesgos", "int32_t"),
                        ("mult", "int32_t"), ("desp", "int8_t")):
            if c[k] is not None:
                t.append(_array(tipo, f"{nombre}_c{i}_{k}", c[k]))
                ptr[k] = f"{nombre}_c{i}_{k}"
            else:
                ptr[k] = "nullptr"
        por_canal = int(c["mult"] is not None and c["mult"].size > 1)
        campos = ", ".join(str(c[k]) for k in int8.CAMPOS)
        filas.append(
            f"  {{{campos},\n   {ptr['pesos']}, {ptr['sesgos']}, "
            f"{ptr['mult']}, {ptr['desp']}, {por_canal}}},  "
            f"// {int8.NOMBRES[c['tipo']]}\n")
    tam = red.tamanos()
    t.append(f"static const red_int8::Capa {nombre}_capas[] = {{\n" +
             "".join(filas) + "};\n")
    t.append(
        f"static const red_int8::Red red_{nombre} = {{{nombre}_capas, "
        f"{len(red.capas)}, {max(tam[1:])}, {tam[0]}, {tam[-1]}, "
        f"{_flotante(red.esc_ent)}, {red.cero_ent}, "
        f"{_flotante(red.esc_sal)}, {red.cero_sal}}};\n")
    t.append(f"constexpr int {nombre}_tam_max = {max(tam[1:])};\n"
             f"constexpr int {nombre}_n_ent = {tam[0]};\n"
             f"constexpr int {nombre}_n_sal = {tam[-1]};\n\n")
    if clases:
        t.append(
            f"static const char* const {nombre}_clases"
            f"[{len(clases)}] = {{"
            + ", ".join(f'"{c}"' for c in clases) + "};\n")
    px = np.asarray(pruebas_x, np.int8)
    py = np.asarray(pruebas_y, np.int8)
    t.append(
        f"// {len(px)} entradas de prueba y la salida int8 "
        "que dio TFLite.\n"
    )
    t.append(f"constexpr int {nombre}_n_pruebas = {len(px)};\n")
    t.append(
        _array("int8_t", f"{nombre}_prueba_ent",
               px).replace(f"[{px.size}]",
                           f"[{len(px)}][{px[0].size}]"))
    t.append(
        _array("int8_t", f"{nombre}_prueba_sal",
               py).replace(f"[{py.size}]",
                           f"[{len(py)}][{py[0].size}]"))
    if etiquetas is not None:
        t.append(_array("uint8_t", f"{nombre}_prueba_clase", etiquetas))
    Path(ruta_h).write_text("".join(t), encoding="utf-8")
