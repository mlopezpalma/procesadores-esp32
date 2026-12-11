"""Diseño de filtros digitales para el ESP32 (capítulo 64).

- FIR por ventanas (firwin, ventana de Kaiser con la fórmula de Kaiser
  de Oppenheim y Schafer) y equirrizado con Parks-McClellan (remez).
- IIR clásicos (Butterworth, Chebyshev I, Bessel) en secciones de
  segundo orden (SOS), con a0 = 1 en cada sección.
- Biquads del Audio EQ Cookbook de R. Bristow-Johnson (W3C, 2021).
- Cuantificación de coeficientes: Q15 para FIR y Q14 para biquads.
- Simulación exacta en coma fija de lo que hace el C++ (dsp_libro),
  para acotar el error y buscar ciclos límite.

Convenio de SOS: matriz (secciones × 6) [b0 b1 b2 1 a1 a2], el mismo
de scipy.signal.sosfilt. En C++ solo se guardan b0 b1 b2 a1 a2.
"""
from __future__ import annotations

import math

import numpy as np
from scipy import signal

# ---------------------------------------------------------------- FIR


def fir_ventana(n: int, fc, fs: float, ventana="hamming",
                tipo: str = "lowpass") -> np.ndarray:
    """FIR de n coeficientes por el método de ventanas.

    fc en hercios (un número, o dos para paso banda); ventana es un
    nombre de scipy («hamming», «hann», «blackman») o («kaiser», beta).
    """
    return signal.firwin(n, fc, window=ventana, pass_zero=tipo, fs=fs)


def kaiser_orden(atenuacion_db: float, transicion_hz: float,
                 fs: float) -> tuple[int, float]:
    """Número de coeficientes y beta de Kaiser (fórmula empírica de
    Kaiser: N − 1 = (A − 7,95) / (2,285·Δω), Δω en rad/muestra)."""
    return signal.kaiserord(atenuacion_db, transicion_hz / (fs / 2))


def fir_kaiser(atenuacion_db: float, fp: float, fsb: float, fs: float):
    """Paso bajo FIR con ventana de Kaiser que cumple la atenuación
    pedida en la banda de paso y en la de rechazo (mismo rizado δ)."""
    n, beta = kaiser_orden(atenuacion_db, fsb - fp, fs)
    if n % 2 == 0:
        n += 1                        # tipo I: retardo entero
    return signal.firwin(n, (fp + fsb) / 2, window=("kaiser", beta),
                         fs=fs)


def fir_remez(n: int, fp: float, fsb: float, fs: float,
              peso_rechazo: float = 1.0) -> np.ndarray:
    """Paso bajo equirrizado de Parks-McClellan con n coeficientes."""
    return signal.remez(n, [0, fp, fsb, fs / 2], [1, 0],
                        weight=[1, peso_rechazo], fs=fs)


def rizados(h: np.ndarray, fp: float, fsb: float, fs: float,
            puntos: int = 8192) -> tuple[float, float]:
    """(rizado de la banda de paso en dB pico a pico, atenuación mínima
    de la banda de rechazo en dB) de un paso bajo FIR o (b, a)."""
    b, a = (h, [1.0]) if not isinstance(h, tuple) else h
    f, H = signal.freqz(b, a, worN=puntos, fs=fs)
    m = np.abs(H)
    paso = m[f <= fp]
    rech = m[f >= fsb]
    rizo = 20 * np.log10(paso.max() / paso.min())
    aten = -20 * np.log10(rech.max() / paso.max())
    return float(rizo), float(aten)


def minimo_remez(fp, fsb, fs, rizado_db, atenuacion_db, nmax=400):
    """Menor número de coeficientes (impar) con el que remez cumple la
    especificación. El peso iguala los errores relativos: δp/δs."""
    dp = (10 ** (rizado_db / 20) - 1) / (10 ** (rizado_db / 20) + 1)
    ds = 10 ** (-atenuacion_db / 20)
    for n in range(3, nmax, 2):
        try:
            h = fir_remez(n, fp, fsb, fs, peso_rechazo=dp / ds)
        except ValueError:
            continue
        r, a = rizados(h, fp, fsb, fs)
        if r <= rizado_db and a >= atenuacion_db:
            return n, h
    raise ValueError("no se alcanza la especificación")


def minimo_ventana(fp, fsb, fs, rizado_db, atenuacion_db, ventana,
                   nmax=600):
    """Menor número de coeficientes (impar) con el que la ventana dada
    cumple la especificación (fc en el centro de la transición)."""
    for n in range(3, nmax, 2):
        h = fir_ventana(n, (fp + fsb) / 2, fs, ventana)
        r, a = rizados(h, fp, fsb, fs)
        if r <= rizado_db and a >= atenuacion_db:
            return n, h
    raise ValueError(f"no se alcanza la especificación ({ventana})")


# ---------------------------------------------------------------- IIR


def escala_secciones(sos: np.ndarray) -> np.ndarray:
    """Reparte la ganancia (escalado L∞ acumulado): tras cada sección,
    salvo la última, la respuesta de la cascada hasta ahí tiene un
    máximo de 1, así que ninguna señal intermedia pasa del fondo de
    escala con un seno; la última sección devuelve la ganancia total."""
    s = np.array(sos, dtype=float)
    _, h = signal.sosfreqz(s, worN=4096)
    total = float(np.max(np.abs(h)))
    for k in range(len(s) - 1):
        _, h = signal.sosfreqz(s[:k + 1], worN=4096)
        s[k, :3] /= float(np.max(np.abs(h)))
    _, h = signal.sosfreqz(s, worN=4096)
    s[-1, :3] *= total / float(np.max(np.abs(h)))
    return s


def iir_sos(familia: str, orden: int, fc, fs: float,
            tipo: str = "lowpass", rizado_db: float = 1.0):
    """IIR clásico en SOS, con la ganancia repartida entre secciones:
    familia «butter», «cheby1» o «bessel»."""
    if familia == "butter":
        s = signal.butter(orden, fc, tipo, fs=fs, output="sos")
    elif familia == "cheby1":
        s = signal.cheby1(orden, rizado_db, fc, tipo, fs=fs,
                          output="sos")
    elif familia == "bessel":
        s = signal.bessel(orden, fc, tipo, fs=fs, output="sos",
                          norm="delay")
    else:
        raise ValueError(familia)
    return escala_secciones(s)


def orden_butter(fp, fsb, fs, rizado_db, atenuacion_db) -> int:
    """Orden mínimo de Butterworth (frecuencias predistorsionadas por
    la transformación bilineal): N ≥ log(ε_s/ε_p) / log(Ω_s/Ω_p)."""
    wp = math.tan(math.pi * fp / fs)
    ws = math.tan(math.pi * fsb / fs)
    num = math.log10((10 ** (atenuacion_db / 10) - 1)
                     / (10 ** (rizado_db / 10) - 1))
    return math.ceil(num / (2 * math.log10(ws / wp)))


def orden_cheby1(fp, fsb, fs, rizado_db, atenuacion_db) -> int:
    """Orden mínimo de Chebyshev I con acosh en lugar de log."""
    wp = math.tan(math.pi * fp / fs)
    ws = math.tan(math.pi * fsb / fs)
    r = math.sqrt((10 ** (atenuacion_db / 10) - 1)
                  / (10 ** (rizado_db / 10) - 1))
    return math.ceil(math.acosh(r) / math.acosh(ws / wp))


# ------------------------------------------- Audio EQ Cookbook (RBJ)
# Fuente: «Audio EQ Cookbook», W3C Working Group Note (ed. R. Toy),
# adaptado del texto de R. Bristow-Johnson; W3C Working Group
# Note de 8 de junio de 2021, https://www.w3.org/TR/audio-eq-cookbook/
# A = 10^(ganancia/40), w0 = 2π·f0/fs, alfa = sen(w0)/(2Q).


def biquad_rbj(tipo: str, f0: float, fs: float, q: float = 0.7071,
               ganancia_db: float = 0.0) -> np.ndarray:
    """Una sección [b0 b1 b2 1 a1 a2] normalizada por a0."""
    A = 10 ** (ganancia_db / 40)
    w0 = 2 * math.pi * f0 / fs
    c, s = math.cos(w0), math.sin(w0)
    al = s / (2 * q)
    ra = 2 * math.sqrt(A) * al
    if tipo == "paso_bajo":
        b = [(1 - c) / 2, 1 - c, (1 - c) / 2]
        a = [1 + al, -2 * c, 1 - al]
    elif tipo == "paso_alto":
        b = [(1 + c) / 2, -(1 + c), (1 + c) / 2]
        a = [1 + al, -2 * c, 1 - al]
    elif tipo == "paso_banda":           # ganancia de pico 0 dB
        b = [al, 0.0, -al]
        a = [1 + al, -2 * c, 1 - al]
    elif tipo == "notch":
        b = [1.0, -2 * c, 1.0]
        a = [1 + al, -2 * c, 1 - al]
    elif tipo == "peaking":
        b = [1 + al * A, -2 * c, 1 - al * A]
        a = [1 + al / A, -2 * c, 1 - al / A]
    elif tipo == "shelf_bajo":
        b = [A * ((A + 1) - (A - 1) * c + ra),
             2 * A * ((A - 1) - (A + 1) * c),
             A * ((A + 1) - (A - 1) * c - ra)]
        a = [(A + 1) + (A - 1) * c + ra,
             -2 * ((A - 1) + (A + 1) * c),
             (A + 1) + (A - 1) * c - ra]
    elif tipo == "shelf_alto":
        b = [A * ((A + 1) + (A - 1) * c + ra),
             -2 * A * ((A - 1) + (A + 1) * c),
             A * ((A + 1) + (A - 1) * c - ra)]
        a = [(A + 1) - (A - 1) * c + ra,
             2 * ((A - 1) - (A + 1) * c),
             (A + 1) - (A - 1) * c - ra]
    else:
        raise ValueError(tipo)
    a0 = a[0]
    return np.array([b[0] / a0, b[1] / a0, b[2] / a0, 1.0,
                     a[1] / a0, a[2] / a0])


def centros_ecualizador(n_bandas: int) -> list[float]:
    """Centros de banda: 10 bandas de una octava, 1000·2^(k−5) Hz
    (31,25 Hz…16 kHz), o 5 de dos octavas, 1000·4^(k−2) Hz."""
    if n_bandas == 10:
        return [1000.0 * 2 ** (k - 5) for k in range(10)]
    if n_bandas == 5:
        return [1000.0 * 4 ** (k - 2) for k in range(5)]
    raise ValueError("5 o 10 bandas")


def ecualizador(ganancias_db, fs: float) -> np.ndarray:
    """Ecualizador gráfico: un biquad peaking por banda, con el Q que da
    el ancho de una octava (10 bandas) o de dos (5 bandas)."""
    n = len(ganancias_db)
    q = q_de_octavas(1 if n == 10 else 2)
    return np.vstack([biquad_rbj("peaking", f, fs, q, g)
                      for f, g in zip(centros_ecualizador(n),
                                      ganancias_db)])


def q_de_octavas(n_oct: float) -> float:
    """Q de un filtro de banda con ancho de n octavas entre los puntos
    de media potencia: Q = √(2ⁿ) / (2ⁿ − 1)."""
    return math.sqrt(2 ** n_oct) / (2 ** n_oct - 1)


# ------------------------------------------------- respuesta y polos


def respuesta(sos_o_b, fs: float, f=None, a=None):
    """(f, módulo en dB, fase desenrollada en grados, retardo de grupo
    en muestras) de un SOS (matriz) o de un FIR (vector b)."""
    if f is None:
        f = np.linspace(1, fs / 2 * 0.999, 2048)
    if np.ndim(sos_o_b) == 2:
        _, H = signal.sosfreqz(sos_o_b, worN=f, fs=fs)
        b, aa = signal.sos2tf(sos_o_b)
    else:
        b = np.asarray(sos_o_b)
        aa = np.array([1.0]) if a is None else a
        _, H = signal.freqz(b, aa, worN=f, fs=fs)
    _, gd = signal.group_delay((b, aa), w=f, fs=fs)
    mod = 20 * np.log10(np.maximum(np.abs(H), 1e-12))
    fase = np.degrees(np.unwrap(np.angle(H)))
    return f, mod, fase, gd


def polos_ceros(sos: np.ndarray):
    z, p, _ = signal.sos2zpk(sos)
    return z, p


def estable(sos: np.ndarray) -> bool:
    return bool(np.all(np.abs(polos_ceros(sos)[1]) < 1))


# -------------------------------------------------- coma fija (Q15)
Q15 = 1 << 15
Q14 = 1 << 14


def a_q15(h) -> np.ndarray:
    """Coeficientes FIR en Q15 con redondeo y saturación a int16."""
    return np.clip(np.round(np.asarray(h) * Q15), -32768, 32767
                   ).astype(np.int64)


def a_q14(sos) -> np.ndarray:
    """Coeficientes de biquad [b0 b1 b2 a1 a2] en Q14 (Q2.14): |c| < 2,
    y |a1| llega a 2 cuando los polos se acercan a z = 1."""
    c = np.asarray(sos)[:, [0, 1, 2, 4, 5]]
    if np.any(np.abs(c) >= 2):
        raise ValueError("algún coeficiente no cabe en Q14 (|c| ≥ 2): "
                         "reparte la ganancia entre secciones")
    return np.round(c * Q14).astype(np.int64)


def sos_de_q14(q) -> np.ndarray:
    """SOS en coma flotante a partir de los enteros Q14."""
    q = np.asarray(q, dtype=float) / Q14
    return np.column_stack([q[:, 0], q[:, 1], q[:, 2], np.ones(len(q)),
                            q[:, 3], q[:, 4]])


def fir_q15(xq: np.ndarray, hq: np.ndarray) -> np.ndarray:
    """Lo mismo que FirQ15 de dsp_libro: acumulador ancho (sin pérdida),
    redondeo al más próximo y saturación a int16 una sola vez."""
    acc = np.convolve(xq.astype(np.int64), hq.astype(np.int64))
    acc = acc[:len(xq)]
    return np.clip((acc + (1 << 14)) >> 15, -32768, 32767)


def biquad_q14(xq: np.ndarray, q: np.ndarray,
               redondeo: str = "cercano") -> np.ndarray:
    """Cascada de biquads en forma directa I con coeficientes Q14 y
    muestras Q15, como BiquadQ14 de dsp_libro. redondeo: «cercano»
    (suma 2^13 y desplaza) o «cero» (trunca hacia cero: magnitud)."""
    y = np.asarray(xq, dtype=np.int64).copy()
    for b0, b1, b2, a1, a2 in np.asarray(q, dtype=np.int64):
        x1 = x2 = y1 = y2 = 0
        sal = np.empty_like(y)
        for n, x0 in enumerate(y):
            acc = b0 * x0 + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
            if redondeo == "cercano":
                v = (acc + (1 << 13)) >> 14
            else:
                v = int(acc / Q14)            # trunca hacia cero
            v = max(-32768, min(32767, v))
            sal[n] = v
            x2, x1, y2, y1 = x1, x0, y1, v
        y = sal
    return y


def cota_error_sos_q14(q) -> float:
    """Cota del error (LSB de Q15) entre la cascada Q14 con redondeo y
    la misma cascada calculada sin redondeos con los mismos
    coeficientes. Cada sección añade un error e_k, |e_k| ≤ 1/2 LSB, que
    entra en su recursión (1/A_k) y atraviesa las secciones siguientes:
    |error| ≤ ½·Σ_k ‖h_k‖₁, con h_k la respuesta al impulso de
    (1/A_k)·Π_{j>k} H_j. Se calcula con 20 000 muestras."""
    sos = sos_de_q14(q)
    imp = np.zeros(20000)
    imp[0] = 1.0
    total = 0.0
    for k in range(len(sos)):
        r = signal.lfilter([1.0], [1.0, sos[k, 4], sos[k, 5]], imp)
        if k + 1 < len(sos):
            r = signal.sosfilt(sos[k + 1:], r)
        total += np.sum(np.abs(r))
    return 0.5 * total


def ciclo_limite(a1: float, a2: float, x0: int = 1000,
                 n: int = 2000, redondeo: str = "cercano") -> int:
    """Amplitud (LSB) que queda tras n muestras sin entrada en el
    resonador y[n] = −a1·y[n−1] − a2·y[n−2] en Q14, a partir de y = x0.
    0 si se apaga; > 0 si hay un ciclo límite."""
    q = np.array([[Q14, 0, 0, round(a1 * Q14), round(a2 * Q14)]])
    x = np.zeros(n, dtype=np.int64)
    x[0] = x0
    y = biquad_q14(x, q, redondeo)
    return int(np.max(np.abs(y[-200:])))
