"""Datos sintéticos de los capítulos 68 y 69, todos con semilla fija.

No son medidas: son simulaciones pensadas para que el lector entrene,
cuantice y compruebe los modelos sin hardware. Los datos reales se
capturan con la placa (proyecto 69a y python/tinyml/capturar.py), y
con ellos la precisión será menor que la que se mide aquí.

- formas(): imágenes 32×32 en gris de cuatro clases (nada, círculo,
  cuadrado, cruz) con fondo en degradado, ruido y giros.
- objetos(): imágenes 96×96 con 0–4 discos y anillos, y su rejilla de
  etiquetas de 12×12 celdas (una celda = 8×8 píxeles), como en FOMO.
- gestos(): ventanas de 64 muestras a 50 Hz de una IMU de 6 ejes con
  cinco gestos.
- vibraciones(): ventanas de 256 muestras a 1 kHz de un motor sano o
  con tres averías, sus 32 bandas de energía y su valor eficaz.
"""
from __future__ import annotations

import numpy as np

CLASES_FORMAS = ["nada", "círculo", "cuadrado", "cruz"]
CLASES_OBJETOS = ["fondo", "disco", "anillo"]
CLASES_GESTOS = ["reposo", "sacudida", "círculo", "giro", "golpe"]
AVERIAS = ["sano", "desequilibrio", "holgura", "rodamiento"]

LADO_FORMAS = 32
LADO_OBJETOS = 96
CELDA = 8  # píxeles por celda de la rejilla FOMO
FS_GESTOS = 50.0  # Hz
MUESTRAS_GESTO = 64  # 1,28 s
FS_VIB = 1000.0  # Hz, como el ICM-42688-P del cap. 21
MUESTRAS_VIB = 256
BANDAS = 32  # bandas de 4 casillas de la FFT
ESCALA_ACEL = 2.0  # g: la entrada se divide por esto
ESCALA_GIRO = 500.0  # °/s


# ------------------------------------------------------------ imágenes
def _fondo(rng, lado):
    """Degradado lineal de dirección y nivel al azar, más ruido."""
    y, x = np.mgrid[0:lado, 0:lado] / (lado - 1)
    ang = rng.uniform(0, 2 * np.pi)
    base = rng.uniform(40, 170)
    pend = rng.uniform(-50, 50)
    img = base + pend * (np.cos(ang) * x + np.sin(ang) * y)
    return img + rng.normal(0, rng.uniform(3, 12), (lado, lado))


def _forma(rng, clase, lado):
    """Máscara 0/1 de la forma, con tamaño, posición y giro al azar."""
    y, x = np.mgrid[0:lado, 0:lado].astype(float)
    r = rng.uniform(0.18, 0.36) * lado
    cx, cy = rng.uniform(r + 1, lado - r - 1, 2)
    ang = rng.uniform(-0.35, 0.35)  # ±20°
    u = (x - cx) * np.cos(ang) + (y - cy) * np.sin(ang)
    v = -(x - cx) * np.sin(ang) + (y - cy) * np.cos(ang)
    if clase == 1:
        return (u**2 + v**2 <= r**2).astype(float)
    if clase == 2:
        lado_c = r * 0.85
        return ((abs(u) <= lado_c) & (abs(v) <= lado_c)).astype(float)
    grosor = r * rng.uniform(0.25, 0.4)
    return (((abs(u) <= grosor) & (abs(v) <= r))
            | ((abs(v) <= grosor) & (abs(u) <= r))).astype(float)


def formas(n, semilla=68):
    """n imágenes uint8 de 32×32 y sus clases (0–3), equilibradas."""
    rng = np.random.default_rng(semilla)
    imgs = np.empty((n, LADO_FORMAS, LADO_FORMAS), np.uint8)
    clases = np.arange(n) % 4
    rng.shuffle(clases)
    for i, c in enumerate(clases):
        img = _fondo(rng, LADO_FORMAS)
        if c:
            contraste = rng.choice([-1, 1]) * rng.uniform(45, 100)
            img = img + contraste * _forma(rng, c, LADO_FORMAS)
        imgs[i] = np.clip(np.rint(img), 0, 255)
    return imgs, clases.astype(np.int64)


def objetos(n, semilla=681):
    """n imágenes 96×96, sus rejillas 12×12 de clases y los centros.

    Cada imagen lleva de 0 a 4 objetos sin solaparse: discos macizos
    (clase 1) y anillos (clase 2). La celda que contiene el centro de
    un objeto toma su clase; el resto es fondo (0)."""
    rng = np.random.default_rng(semilla)
    lado, g = LADO_OBJETOS, LADO_OBJETOS // CELDA
    imgs = np.empty((n, lado, lado), np.uint8)
    rejillas = np.zeros((n, g, g), np.int64)
    centros = []
    y, x = np.mgrid[0:lado, 0:lado].astype(float)
    for i in range(n):
        img = _fondo(rng, lado)
        lista = []
        for _ in range(rng.integers(0, 5)):
            for _intento in range(20):
                r = rng.uniform(4.5, 8.0)
                cx, cy = rng.uniform(r + 1, lado - r - 1, 2)
                if all(
                        np.hypot(cx - a, cy - b) > r + rb + 4
                        for a, b, _, rb in lista):
                    break
            else:
                continue
            clase = int(rng.integers(1, 3))
            d2 = (x - cx)**2 + (y - cy)**2
            mascara = d2 <= r**2
            if clase == 2:
                mascara &= d2 >= (r * 0.55)**2
            contraste = rng.choice([-1, 1]) * rng.uniform(50, 100)
            img = img + contraste * mascara
            lista.append((cx, cy, clase, r))
            rejillas[i, int(cy) // CELDA, int(cx) // CELDA] = clase
        imgs[i] = np.clip(np.rint(img), 0, 255)
        centros.append([(a, b, c) for a, b, c, _ in lista])
    return imgs, rejillas, centros


# -------------------------------------------------------------- gestos
def _rotx(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def _roty(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def _gesto(rng, clase):
    """Una ventana (64, 6): ax, ay, az en g y gx, gy, gz en °/s."""
    n, dt = MUESTRAS_GESTO, 1 / FS_GESTOS
    t = np.arange(n) * dt
    # orientación de reposo de la muñeca: gravedad casi en +z
    R0 = _rotx(rng.normal(0, 0.5)) @ _roty(rng.normal(0, 0.5))
    acel_din = np.zeros((n, 3))  # aceleración propia, en g
    giro = np.zeros((n, 3))  # °/s
    ang_x = np.zeros(n)  # giro alrededor de x (rad)
    dur = rng.uniform(0.6, 1.0)  # duración del gesto, s
    # el gesto puede quedar cortado por el borde de la ventana, como
    # pasa con una ventana deslizante sobre datos reales
    t0 = rng.uniform(-0.35 * dur, n * dt - 0.65 * dur)
    dentro = (t >= t0) & (t < t0 + dur)
    fase = np.clip((t - t0) / dur, 0, 1)
    env = np.sin(np.pi * fase) * dentro  # envolvente suave
    env *= rng.uniform(0.35, 1.0)  # gestos flojos y enérgicos
    if clase == 1:  # sacudida lateral, 2,5–5 Hz
        f = rng.uniform(2.5, 5)
        acel_din[:, 0] = rng.uniform(0.5, 2.0) * env * np.sin(
            2 * np.pi * f * (t - t0))
        giro[:, 2] = rng.uniform(40, 120) * env * np.cos(2 * np.pi * f *
                                                         (t - t0))
    elif clase == 2:  # círculo en el plano x-z
        a = rng.uniform(0.25, 0.9)
        w = 2 * np.pi * fase * rng.choice([-1, 1])
        acel_din[:, 0] = a * env * np.cos(w)
        acel_din[:, 2] = a * env * np.sin(w)
        giro[:, 1] = rng.uniform(20, 60) * env
    elif clase == 3:  # giro de muñeca de ±90° y vuelta
        amp = rng.uniform(0.6, 1.7) * rng.choice([-1, 1])
        ang_x = amp * np.sin(np.pi * fase)**2 * dentro
        giro[:, 0] = np.degrees(np.gradient(ang_x, dt))
    elif clase == 4:  # golpe hacia delante
        tg = t0 + rng.uniform(0.2, 0.4) * dur
        s = rng.uniform(0.04, 0.07)
        a = rng.uniform(0.8, 3.0)
        acel_din[:, 1] = a * (np.exp(-(
            (t - tg) / s)**2) - 0.8 * np.exp(-(
                (t - tg - 2.5 * s) / s)**2))
    # temblor y deriva lenta de la mano en todas las clases
    acel_din += rng.normal(0, 0.06, (n, 3))
    giro += rng.normal(0, 6.0, (n, 3))
    fd = rng.uniform(0.2, 1.0)
    acel_din += rng.uniform(0, 0.15,
                            3) * np.sin(2 * np.pi * fd * t[:, None] +
                                        rng.uniform(0, 2 * np.pi, 3))
    g = np.array([0, 0, 1.0])
    acel = np.empty((n, 3))
    for k in range(n):  # la gravedad gira con la muñeca
        acel[k] = (_rotx(ang_x[k]).T @ R0.T @ g) + acel_din[k]
    acel += rng.normal(0, 0.01, (n, 3))  # ruido del sensor
    giro += rng.normal(0, 0.5, (n, 3))
    return np.hstack([acel, giro])


def gestos(n, semilla=69):
    """n ventanas (64, 6) en unidades físicas y sus clases (0–4)."""
    rng = np.random.default_rng(semilla)
    clases = np.arange(n) % len(CLASES_GESTOS)
    rng.shuffle(clases)
    x = np.stack([_gesto(rng, c) for c in clases])
    return x.astype(np.float32), clases.astype(np.int64)


def normalizar_gesto(v):
    """De unidades físicas a la entrada de la red (±1 = escala)."""
    v = np.asarray(v, np.float32)
    return np.concatenate(
        [v[..., :3] / ESCALA_ACEL, v[..., 3:] / ESCALA_GIRO], axis=-1)


# --------------------------------------------------------- vibraciones
def _vibracion(rng, averia):
    """256 muestras del eje z, en g, de un motor de 2 polos a 50 Hz."""
    n = MUESTRAS_VIB
    t = np.arange(n) / FS_VIB
    f0 = rng.uniform(47.5, 49.5)  # giro con deslizamiento
    a1 = rng.uniform(0.04, 0.06)  # 1×, en g
    x = a1 * np.sin(2 * np.pi * f0 * t + rng.uniform(0, 2 * np.pi))
    x += rng.uniform(0.01, 0.02) * np.sin(2 * np.pi * 2 * f0 * t +
                                          rng.uniform(0, 2 * np.pi))
    if averia == 1:  # desequilibrio: 1× crece
        x += rng.uniform(2.0, 3.0) * a1 * np.sin(2 * np.pi * f0 * t)
    elif averia == 2:  # holgura: muchos armónicos
        for k in range(3, 10):
            x += rng.uniform(0.008,
                             0.02) * np.sin(2 * np.pi * k * f0 * t +
                                            rng.uniform(0, 2 * np.pi))
    elif averia == 3:  # rodamiento: impactos a BPFO
        bpfo = 3.58 * f0
        fres = rng.uniform(280, 380)  # resonancia de la carcasa
        fase0 = rng.uniform(0, 1 / bpfo)
        tau = (t - fase0) % (1 / bpfo)
        x += rng.uniform(0.04, 0.08) * np.exp(-tau / 0.004) * np.sin(
            2 * np.pi * fres * tau)
    x += rng.normal(0, 0.004, n)  # ruido del sensor y la máquina
    return x


def bandas(x):
    """32 bandas: log10 de la potencia media en 4 casillas de la FFT.

    Ventana de Hann, sin la media; la casilla 0 (continua) se descarta,
    así que la banda b usa las casillas 4b+1 … 4b+4. Es exactamente lo
    que calcula include/bandas.h en la placa."""
    x = np.asarray(x, np.float64)
    n = x.shape[-1]
    w = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(n) / (n - 1))
    xc = (x - x.mean(axis=-1, keepdims=True)) * w
    p = np.abs(np.fft.rfft(xc, axis=-1))**2 / n
    p = p[..., 1:BANDAS * 4 + 1].reshape(*x.shape[:-1], BANDAS, 4)
    return np.log10(p.mean(axis=-1) + 1e-7).astype(np.float32)


def vibraciones(n, semilla=691, averia=0):
    """n ventanas de señal (n, 256) de un tipo de máquina (0 = sana)."""
    rng = np.random.default_rng(semilla + 1000 * averia)
    return np.stack([_vibracion(rng, averia)
                     for _ in range(n)]).astype(np.float32)


def valor_eficaz(x):
    """Valor eficaz (g) de cada ventana, sin la media."""
    x = np.asarray(x, np.float64)
    return np.sqrt(
        ((x - x.mean(axis=-1, keepdims=True))**2).mean(axis=-1))
