"""Resumen de un .tflite: operaciones, parámetros y MAC.

Cuenta las MAC de CONV_2D, DEPTHWISE_CONV_2D y FULLY_CONNECTED a
partir de las formas de los tensores, y los bytes de pesos. Sirve para
el modelo person_detection, que no es nuestro, y para comparar con los
de entrenar.py. Necesita TensorFlow (solo para leer el FlatBuffer).

Uso:
    python -m tinyml.resumen_tflite modelo.tflite [salida.json]
    python -m tinyml.resumen_tflite --desde-cc \
        person_detect_model_data.cc salida.json
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np


def bytes_de_cc(ruta: str | Path) -> bytes:
    """Extrae el array de un .cc de convert_bytes_to_c_source."""
    texto = Path(ruta).read_text()
    cuerpo = texto[texto.index("{", texto.index("[]")) +
                   1:texto.index("};")]
    return bytes(
        int(v, 16) for v in re.findall(r"0x[0-9a-fA-F]{2}", cuerpo))


def resumir(datos: bytes) -> dict:
    from tensorflow.lite.python import schema_py_generated as esquema
    from tensorflow.lite.tools import flatbuffer_utils as fbu
    modelo = fbu.convert_bytearray_to_object(bytearray(datos))
    sub = modelo.subgraphs[0]
    codigos = {
        v: k
        for k, v in vars(esquema.BuiltinOperator).items()
        if not k.startswith("_")
    }
    t = sub.tensors
    macs, ops, vivos = 0, Counter(), 0
    for op in sub.operators:
        # bytes de la entrada (de datos, no constante) y de la salida
        vivos = max(
            vivos,
            int(np.prod(t[op.inputs[0]].shape)) +
            int(np.prod(t[op.outputs[0]].shape)))
        oc = modelo.operatorCodes[op.opcodeIndex]
        nombre = codigos[max(oc.builtinCode, oc.deprecatedBuiltinCode)]
        ops[nombre] += 1
        sal = t[op.outputs[0]].shape
        if nombre == "CONV_2D":
            w = t[op.inputs[1]].shape  # [co, kh, kw, ci]
            macs += int(np.prod(sal[1:])) * int(w[1] * w[2] * w[3])
        elif nombre == "DEPTHWISE_CONV_2D":
            w = t[op.inputs[1]].shape  # [1, kh, kw, co]
            macs += int(np.prod(sal[1:])) * int(w[1] * w[2])
        elif nombre == "FULLY_CONNECTED":
            w = t[op.inputs[1]].shape
            macs += int(w[0] * w[1])
    pesos = sum(
        len(b.data) for b in modelo.buffers if b.data is not None)
    ent = t[sub.inputs[0]]
    return {
        "bytes": len(datos),
        "bytes_pesos": int(pesos),
        "macs": int(macs),
        "vivos": vivos,
        "operaciones": dict(ops),
        "entrada": [int(v) for v in ent.shape]
    }


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "--desde-cc":
        r = resumir(bytes_de_cc(a[1]))
        destino = a[2]
    else:
        r = resumir(Path(a[0]).read_bytes())
        destino = a[1] if len(a) > 1 else None
    texto = json.dumps(r, ensure_ascii=False, indent=1)
    if destino:
        Path(destino).write_text(texto, encoding="utf-8")
    print(texto)
