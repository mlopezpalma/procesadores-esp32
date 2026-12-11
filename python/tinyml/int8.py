"""Inferencia int8 de referencia en NumPy, con la aritmética de TFLite.

Hace lo mismo que include/red_int8.h en la placa y en el PC, operación
por operación y con enteros, para comprobar que los tres (TFLite en
Python, esta versión NumPy y el C++ compilado con g++) dan los mismos
bytes. Solo tiene las capas que usan los modelos del libro: CONV_2D,
MAX_POOL_2D, FULLY_CONNECTED y RESHAPE (que no mueve ningún dato).

La red se describe con un .npz que escribe exportar.py: una lista de
capas con sus tamaños, ceros, pesos int8, sesgos int32 y los
multiplicadores en coma fija (mult, desp) de cada canal.

Fórmula de cada neurona (especificación de cuantización de TFLite):
    acc = Σ (x_q − z_x) · w_q + b_q                  (int32)
    y_q = z_y + MBQM(acc, mult, desp)        (redondeos de TFLite)
    y_q = recorte(y_q, act_min, act_max)              (ReLU fusionada)
con w de cero nulo (simétrico) y b de escala s_x · s_w.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np

CONV, MAXPOOL, DENSA, FORMA = 0, 1, 2, 3
NOMBRES = {
    CONV: "CONV_2D",
    MAXPOOL: "MAX_POOL_2D",
    DENSA: "FULLY_CONNECTED",
    FORMA: "RESHAPE"
}
CAMPOS = ("tipo", "eh", "ew", "ec", "sh", "sw", "sc", "kh", "kw", "ph",
          "pw", "pad_h", "pad_w", "cero_ent", "cero_sal", "act_min",
          "act_max")


# ------------------------------------------ coma fija como en TFLite
def cuantizar_multiplicador(m: float) -> tuple[int, int]:
    """QuantizeMultiplier de TFLite: m = mult · 2^(desp − 31)."""
    if m == 0.0:
        return 0, 0
    q, desp = math.frexp(m)  # m = q · 2^desp, q en [0,5, 1)
    q_fijo = int(math.floor(q * (1 << 31) + 0.5))  # std::round, q > 0
    if q_fijo == (1 << 31):
        q_fijo //= 2
        desp += 1
    if desp < -31:
        return 0, 0
    return q_fijo, desp


def _alto_doble(a, b):
    """SaturatingRoundingDoublingHighMul (gemmlowp), vectorizada."""
    a = a.astype(np.int64)
    b = np.int64(b) if np.isscalar(b) else b.astype(np.int64)
    ab = a * b
    empuje = np.where(ab >= 0, 1 << 30, 1 - (1 << 30))
    s = ab + empuje
    r = np.sign(s) * (np.abs(s) >> 31)  # división truncada como en C
    satura = (a == -(1 << 31)) & (b == -(1 << 31))
    return np.where(satura, (1 << 31) - 1, r)


def _divide_pot2(x, e):
    """RoundingDivideByPOT: x / 2^e redondeando al más cercano."""
    e = np.asarray(e, np.int64)
    mascara = (np.int64(1) << e) - 1
    resto = x & mascara
    umbral = (mascara >> 1) + (x < 0)
    return (x >> e) + (resto > umbral)


def mbqm(x, mult, desp):
    """MultiplyByQuantizedMultiplier: x · mult · 2^(desp − 31)."""
    mult = np.asarray(mult, np.int64)
    desp = np.asarray(desp, np.int64)
    izq = np.where(desp > 0, desp, 0)
    der = np.where(desp > 0, 0, -desp)
    x = (np.asarray(x, np.int64) << izq).astype(np.int32).astype(
        np.int64)
    return _divide_pot2(_alto_doble(x, mult), der)


# ------------------------------------------------------------- la red
class Red:
    """Red int8 cargada de un .npz de exportar.py."""
    def __init__(self, ruta: str | Path):
        d = np.load(ruta, allow_pickle=False)
        self.capas = []
        for i in range(int(d["n_capas"])):
            c = {k: int(v) for k, v in zip(CAMPOS, d[f"c{i}_campos"])}
            for k in ("pesos", "sesgos", "mult", "desp"):
                clave = f"c{i}_{k}"
                c[k] = d[clave] if clave in d else None
            self.capas.append(c)
        self.esc_ent = float(d["esc_ent"])
        self.cero_ent = int(d["cero_ent"])
        self.esc_sal = float(d["esc_sal"])
        self.cero_sal = int(d["cero_sal"])

    # tamaño de cada tensor de activación, en bytes (int8)
    def tamanos(self) -> list[int]:
        c0 = self.capas[0]
        t = [c0["eh"] * c0["ew"] * c0["ec"]]
        t += [c["sh"] * c["sw"] * c["sc"] for c in self.capas]
        return t

    def parametros(self) -> int:
        return sum(c["pesos"].size + c["sesgos"].size
                   for c in self.capas if c["pesos"] is not None)

    def macs(self) -> int:
        """Multiplicaciones-acumulaciones de una inferencia."""
        total = 0
        for c in self.capas:
            if c["tipo"] == CONV:
                total += c["sh"] * c["sw"] * c["sc"] * c["kh"] * c[
                    "kw"] * c["ec"]
            elif c["tipo"] == DENSA:
                total += c["pesos"].size
        return total

    def cuantizar(self, x):
        v = np.asarray(x, np.float32) / np.float32(self.esc_ent)
        # redondeo «lejos del cero», como red_int8::cuantizar en C++
        q = np.sign(v) * np.floor(np.abs(v) +
                                  np.float32(0.5)) + self.cero_ent
        return np.clip(q, -128, 127).astype(np.int8)

    def descuantizar(self, q):
        return (np.asarray(q, np.float64) -
                self.cero_sal) * self.esc_sal

    def inferir(self, x_q):
        """x_q: (n, …) int8 → (n, salidas) int8."""
        x = np.asarray(x_q, np.int8).reshape(len(x_q), -1)
        for c in self.capas:
            x = _CAPA[c["tipo"]](c, x)
        return x


def _conv(c, x):
    n = len(x)
    img = x.reshape(n, c["eh"], c["ew"], c["ec"]).astype(
        np.int64) - c["cero_ent"]
    # relleno con «cero real» (x − z = 0), como el núcleo de referencia
    kh, kw, ph, pw = c["kh"], c["kw"], c["ph"], c["pw"]
    alto_t = (c["sh"] - 1) * ph + kh
    ancho_t = (c["sw"] - 1) * pw + kw
    rell = np.zeros((n, max(alto_t, c["eh"] + c["pad_h"]),
                     max(ancho_t, c["ew"] + c["pad_w"]), c["ec"]),
                    np.int64)
    rell[:, c["pad_h"]:c["pad_h"] + c["eh"], c["pad_w"]:c["pad_w"] +
         c["ew"]] = img
    w = c["pesos"].astype(np.int64)  # (sc, kh, kw, ec)
    acc = np.zeros((n, c["sh"], c["sw"], c["sc"]), np.int64)
    for i in range(kh):
        for j in range(kw):
            trozo = rell[:, i:i + ph * c["sh"]:ph, j:j +
                         pw * c["sw"]:pw, :]
            acc += np.einsum("nhwc,oc->nhwo", trozo, w[:, i, j, :])
    acc += c["sesgos"].astype(np.int64)
    y = mbqm(acc, c["mult"], c["desp"]) + c["cero_sal"]
    return np.clip(y, c["act_min"],
                   c["act_max"]).astype(np.int8).reshape(n, -1)


def _maxpool(c, x):
    n = len(x)
    img = x.reshape(n, c["eh"], c["ew"], c["ec"])
    y = np.full((n, c["sh"], c["sw"], c["sc"]), -128, np.int8)
    for i in range(c["kh"]):
        for j in range(c["kw"]):
            t = img[:, i:i + c["ph"] * c["sh"]:c["ph"], j:j +
                    c["pw"] * c["sw"]:c["pw"]]
            y = np.maximum(y, t[:, :c["sh"], :c["sw"]])
    return np.clip(y, c["act_min"],
                   c["act_max"]).astype(np.int8).reshape(n, -1)


def _densa(c, x):
    acc = (x.astype(np.int64) - c["cero_ent"]) @ c["pesos"].astype(
        np.int64).T
    acc += c["sesgos"].astype(np.int64)
    y = mbqm(acc, c["mult"], c["desp"]) + c["cero_sal"]
    return np.clip(y, c["act_min"], c["act_max"]).astype(np.int8)


def _forma(c, x):
    return x


_CAPA = {CONV: _conv, MAXPOOL: _maxpool, DENSA: _densa, FORMA: _forma}


def softmax(logitos):
    z = np.asarray(logitos, np.float64)
    z = z - z.max(axis=-1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(axis=-1, keepdims=True)
