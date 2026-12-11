"""Reducción de ruido por tramas (STFT): la referencia de la clase
dsp::ReductorRuido de dsp_voz.h, con las mismas operaciones y el mismo
orden, para comprobar el C++ y para las figuras del capítulo.

Análisis y síntesis. Tramas de N = 512 muestras (32 ms a 16 kHz) que
avanzan H = 256: cada trama se multiplica por la raíz de una ventana
de Hann periódica, se transforma, se multiplica cada cajón k por una
ganancia G_k entre 0 y 1, se antitransforma, se vuelve a multiplicar
por la misma ventana y se suma a la salida (solape y suma). Como
w² de Hann suma 1 con un salto de N/2, con G = 1 sale la entrada
retrasada N − H muestras (16 ms).

Ruido. Las primeras tramas (0,16 s) se toman como ruido; después, el
espectro de ruido R_k se actualiza solo en las tramas cuya energía no
supera la del ruido en más de «umbral_db» (un detector de voz):
R_k ← λ·R_k + (1 − λ)·P_k.

Ganancias, con P_k = |X_k|² y γ_k = P_k / R_k (SNR a posteriori):
- puerta espectral: G = 1 si γ > κ; si no, g_min;
- sustracción espectral de potencia (Boll, 1979) con sobresustracción
  α y suelo β (Berouti y otros, 1979):  G² = máx(1 − α/γ, β/γ) ≤ 1;
- Wiener con la SNR a priori ξ «dirigida por decisión» (Ephraim y
  Malah, 1984): ξ = a·|Ŝ_ant|²/R + (1 − a)·máx(γ − 1, 0),
  G = máx(ξ/(1 + ξ), g_min).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

N = 512
H = 256
RETARDO = N - H
MODOS = {"puerta": 0, "sustraccion": 1, "wiener": 2}


def ventana_raiz_hann(n=N):
    """√ de la ventana de Hann periódica: w²[n] + w²[n + N/2] = 1."""
    return np.sqrt(0.5 - 0.5 * np.cos(2 * np.pi * np.arange(n) / n))


@dataclass
class Parametros:
    modo: str = "wiener"
    alfa: float = 2.0          # sobresustracción
    beta: float = 0.02         # suelo espectral (potencia)
    kappa: float = 4.0         # umbral de la puerta (γ > 4: 6 dB)
    g_min: float = 0.1         # −20 dB: lo que deja pasar al cerrar
    a_dd: float = 0.98         # memoria de la SNR a priori
    lam: float = 0.95          # memoria del espectro de ruido
    umbral_db: float = 4.0     # trama de ruido si E < E_ruido + 4 dB
    tramas_iniciales: int = 10  # ruido puro al empezar (0,16 s)


def ganancia(modo, p, r, ant, prm: Parametros):
    """Ganancia de cada cajón y |Ŝ|² para la trama siguiente."""
    gamma = p / (r + 1e-20)
    if modo == 0:
        g = np.where(gamma > prm.kappa, 1.0, prm.g_min)
    elif modo == 1:
        g2 = np.maximum(1 - prm.alfa / (gamma + 1e-20),
                        prm.beta / (gamma + 1e-20))
        g = np.sqrt(np.minimum(g2, 1.0))
    else:
        xi = (prm.a_dd * ant / (r + 1e-20)
              + (1 - prm.a_dd) * np.maximum(gamma - 1, 0))
        g = np.maximum(xi / (1 + xi), prm.g_min)
    return g, g * g * p


def procesar(x, prm: Parametros | None = None, devolver=False):
    """Salida y (retrasada RETARDO muestras) y, si devolver, también
    las ganancias y el ruido estimado de cada trama."""
    prm = prm or Parametros()
    modo = MODOS[prm.modo]
    w = ventana_raiz_hann()
    x = np.asarray(x, float)
    n_bloques = len(x) // H
    entrada = np.zeros(N)
    ola = np.zeros(N)
    ruido = np.zeros(N // 2 + 1)
    ant = np.zeros(N // 2 + 1)
    y = np.zeros(n_bloques * H)
    ganancias, ruidos, es_ruido = [], [], []
    for m in range(n_bloques):
        entrada = np.concatenate([entrada[H:], x[m * H:(m + 1) * H]])
        X = np.fft.rfft(entrada * w)
        p = X.real ** 2 + X.imag ** 2
        e = np.mean(p)
        if m == 0:
            pass                        # media trama de ceros
        elif m <= prm.tramas_iniciales:
            ruido += (p - ruido) / m    # media de las primeras
            es_ruido.append(True)
        else:
            libre = 10 * np.log10((e + 1e-20)
                                  / (np.mean(ruido) + 1e-20))
            ruido_ahora = libre < prm.umbral_db
            if ruido_ahora:
                ruido = prm.lam * ruido + (1 - prm.lam) * p
            es_ruido.append(ruido_ahora)
        if m <= prm.tramas_iniciales:
            g = np.full_like(p, prm.g_min)  # aún no sabe nada: atenúa
            ant = g * g * p
        else:
            g, ant = ganancia(modo, p, ruido, ant, prm)
        trama = np.fft.irfft(g * X, N) * w
        ola += trama
        y[m * H:(m + 1) * H] = ola[:H]
        ola = np.concatenate([ola[H:], np.zeros(H)])
        if devolver:
            ganancias.append(g)
            ruidos.append(ruido.copy())
    if devolver:
        return y, np.array(ganancias), np.array(ruidos), es_ruido
    return y


def curvas_ganancia(gamma_db, prm: Parametros | None = None):
    """Ganancia en dB frente a la SNR a posteriori γ (dB) en régimen
    estacionario: para Wiener se toma ξ = γ − 1 (sin memoria)."""
    prm = prm or Parametros()
    g = 10 ** (np.asarray(gamma_db) / 10)
    potencia = np.sqrt(np.clip(1 - 1 / g, 0, 1))
    berouti = np.sqrt(np.minimum(np.maximum(1 - prm.alfa / g,
                                            prm.beta / g), 1))
    xi = np.maximum(g - 1, 0)
    wiener = np.maximum(xi / (1 + xi), prm.g_min)
    return {k: 20 * np.log10(np.maximum(v, 1e-6)) for k, v in
            {"potencia": potencia, "berouti": berouti,
             "wiener": wiener}.items()}


def picos_aislados(g, umbral=0.5):
    """Cuenta los «tonos» del ruido musical: cajones que se abren
    (G > umbral) con sus dos vecinos en frecuencia y en el tiempo
    cerrados. g es la matriz tramas × cajones de las ganancias."""
    a = g > umbral
    c = a[1:-1, 1:-1]
    vecinos = (a[1:-1, :-2] | a[1:-1, 2:] | a[:-2, 1:-1] | a[2:, 1:-1])
    return int(np.sum(c & ~vecinos))
