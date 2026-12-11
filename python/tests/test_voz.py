"""Pruebas del paquete voz y de la cabecera C++ dsp_voz.h (capítulo
«Voz: reducción de ruido y reconocimiento»). Todas las señales son
sintéticas y con semilla fija.

1. Reducción de ruido: la mejora de SNR en dB con ruido blanco, rosa y
   de 50 Hz; Wiener deja mucho menos «ruido musical» que la
   sustracción; con G = 1 la cadena de tramas es transparente.
2. LMS y NLMS: convergen a la respuesta desconocida; la pendiente de
   la convergencia del LMS es la de la teoría; por encima de
   2/(L·σ²) el LMS diverge; el NLMS no depende del nivel.
3. Cancelación de ruido con referencia y de eco (ERLE), con el
   detector de doble habla de Geigel.
4. Retardo y suma: 3 dB con ruido incorrelado y el diagrama teórico.
5. Detector de voz y MFCC (propiedades del banco mel y de la DCT).
6. El C++ compilado con g++ da lo mismo que Python.
7. La pasarela HTTP con un reconocedor simulado y las órdenes.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
import threading

import numpy as np
import pytest
from scipy import fft as sfft

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

from voz import (adaptativos as A, haz, mfcc as M, ordenes,  # noqa
                 pasarela as P, reduccion as R, senales as S, vad as V)
from llm import voz as audio  # noqa: E402

LIB = AQUI.parent.parent / "lib" / "dsp_libro" / "src"
FS = 16000


@pytest.fixture(scope="module")
def voz():
    return S.voz_sintetica(5.0)


@pytest.fixture(scope="module")
def arnes(tmp_path_factory):
    gpp = shutil.which("g++")
    if gpp is None:
        pytest.skip("no hay g++ en este PC")
    exe = tmp_path_factory.mktemp("voz") / "arnes_voz"
    subprocess.run([gpp, "-O2", "-std=c++17", "-Wall", "-Wextra",
                    "-Werror", "-I", str(LIB), str(AQUI / "arnes_voz.cpp"),
                    "-o", str(exe)], check=True)
    return exe


def correr(exe, args, datos):
    entrada = "\n".join(repr(float(v)) for v in np.ravel(datos))
    r = subprocess.run([str(exe), *map(str, args)], input=entrada,
                       capture_output=True, text=True, check=True)
    return np.array(r.stdout.split(), float)


# ------------------------------------------------ reducción de ruido
@pytest.mark.parametrize("tipo", ["blanco", "rosa", "50Hz"])
@pytest.mark.parametrize("modo", ["puerta", "sustraccion", "wiener"])
def test_mejora_snr(voz, tipo, modo):
    s, _ = voz
    r = {"blanco": S.ruido_blanco(len(s)), "rosa": S.ruido_rosa(len(s)),
         "50Hz": S.zumbido(len(s))}[tipo]
    x, _ = S.mezclar(s, r, 5)
    y = R.procesar(x, R.Parametros(modo=modo))
    mejora = S.snr_db(s, y, R.RETARDO) - S.snr_db(s, x)
    assert mejora > 4.0, f"{modo} con ruido {tipo}: {mejora:.1f} dB"


def test_wiener_deja_menos_ruido_musical(voz):
    s, _ = voz
    x, _ = S.mezclar(s, S.ruido_blanco(len(s)), 5)
    _, gs, _, _ = R.procesar(x, R.Parametros(modo="sustraccion"), True)
    _, gw, _, _ = R.procesar(x, R.Parametros(modo="wiener"), True)
    assert R.picos_aislados(gw) * 20 < R.picos_aislados(gs)


def test_tramas_transparentes():
    """Con g_min = 1 y Wiener, G = 1 siempre: sale la entrada
    retrasada N − H muestras (√Hann² suma 1 con salto N/2)."""
    x = S.ruido_blanco(8192, 0.1)
    y = R.procesar(x, R.Parametros(modo="wiener", g_min=1.0))
    assert np.max(np.abs(y[R.N:] - x[R.N - R.RETARDO:len(y) - R.RETARDO])) < 1e-12


def test_ruido_estimado_en_las_pausas(voz):
    s, _ = voz
    x, r = S.mezclar(s, S.ruido_blanco(len(s)), 5)
    _, _, ruidos, _ = R.procesar(x, R.Parametros(), True)
    # potencia por cajón esperada: σ²·Σw² = σ²·N/2
    esperado = np.var(r) * R.N / 2
    assert np.mean(ruidos[-1][5:-5]) == pytest.approx(esperado, rel=0.25)


# ------------------------------------------------ LMS y NLMS
def planta(L=32, semilla=5):
    rng = np.random.default_rng(semilla)
    h = rng.normal(0, 1, L) * np.exp(-np.arange(L) / 6)
    return h / np.linalg.norm(h)


def test_lms_converge_con_la_pendiente_de_la_teoria():
    L, mu, sigma2 = 32, 0.005, 1.0
    rng = np.random.default_rng(6)
    h = planta(L)
    x = rng.normal(0, np.sqrt(sigma2), 6000)
    d = np.convolve(x, h)[:6000] + 1e-3 * rng.normal(size=6000)
    _, w, hist = A.lms(x, d, L, mu, h_real=h)
    # pendiente teórica, lejos del suelo que deja el ruido de 1e-3
    teoria = A.pendiente_db(mu, sigma2, L)
    medida = (hist[1200] - hist[200]) / 1000
    assert medida == pytest.approx(teoria, rel=0.2)
    assert hist[-1] < -40                       # suelo del ruido de 1e-3


def test_lms_diverge_por_encima_de_la_cota():
    L = 32
    rng = np.random.default_rng(7)
    h = planta(L)
    x = rng.normal(0, 1, 4000)
    d = np.convolve(x, h)[:4000]
    mu_max = A.mu_max_lms(L, 1.0)
    _, _, bien = A.lms(x, d, L, 0.5 * mu_max, h_real=h)
    _, _, mal = A.lms(x, d, L, 1.3 * mu_max, h_real=h)
    assert bien[-1] < -60 and mal[-1] > 20


def test_nlms_no_depende_del_nivel():
    L = 32
    rng = np.random.default_rng(8)
    h = planta(L)
    for nivel in (0.01, 1.0, 100.0):
        x = nivel * rng.normal(0, 1, 3000)
        d = np.convolve(x, h)[:3000]
        _, _, hist = A.nlms(x, d, L, 0.5, h_real=h)
        assert hist[-1] < -60, nivel


def test_cancelacion_con_referencia(voz):
    """Widrow (1975): el primario lleva voz + ruido que llega por un
    camino desconocido; la referencia, solo el ruido."""
    s, _ = voz
    r = S.ruido_rosa(len(s), 9)
    camino = planta(16, 10)
    d = s + 0.5 * np.convolve(r, camino)[:len(s)]
    e, _, _ = A.nlms(r, d, 32, 0.05)
    mitad = len(s) // 2
    antes = S.snr_db(s[mitad:], d[mitad:])
    despues = S.snr_db(s[mitad:], e[mitad:])
    assert despues - antes > 20


def test_eco_erle_y_doble_habla(voz):
    s, _ = voz
    lejos = S.ruido_rosa(len(s), 11) * 0.05      # voz del otro lado
    sala = A.respuesta_sala(512, FS, 0.05, retardo=40)
    eco = np.convolve(lejos, sala)[:len(s)]
    # 1) solo habla el otro: ERLE en la segunda mitad
    e, _, _ = A.nlms(lejos, eco, 512, 0.5)
    assert A.erle_db(eco, e, len(s) // 2) > 25
    # 2) hablan los dos: con Geigel el filtro no se estropea
    cerca = np.concatenate([np.zeros(len(s) // 2), s[:len(s) - len(s) // 2]])
    d = eco + cerca
    e_sin, w_sin, _ = A.nlms(lejos, d, 512, 0.5)
    e_con, w_con, _ = A.nlms(lejos, d, 512, 0.5, geigel=0.5,
                             retencion=480)
    err = lambda w: np.sum((w - sala) ** 2) / np.sum(sala ** 2)  # noqa
    # sin detector, la voz cercana desajusta el filtro: casi 0 dB
    assert 10 * np.log10(err(w_sin)) > -5
    assert 10 * np.log10(err(w_con)) < -12


# ------------------------------------------------ retardo y suma
def test_retardo_y_suma_gana_3_db_con_ruido_incorrelado(voz):
    s, _ = voz
    d = 0.04
    x1, x2 = haz.onda_plana(s, FS, d, 30)
    n1 = S.ruido_blanco(len(s), 0.05, 12)
    n2 = S.ruido_blanco(len(s), 0.05, 13)
    y = haz.retardo_y_suma(x1 + n1, x2 + n2, d, 30, FS)
    limpia = haz.retardo_y_suma(x1, x2, d, 30, FS)
    snr_in = 10 * np.log10(np.mean(x1 ** 2) / np.mean(n1 ** 2))
    snr_out = 10 * np.log10(np.mean(limpia ** 2)
                            / np.mean((y - limpia) ** 2))
    assert snr_out - snr_in == pytest.approx(10 * np.log10(2), abs=0.3)


@pytest.mark.parametrize("theta", [-90, -60, 0, 30, 60])
def test_diagrama_del_par(theta):
    d, f = 0.04, 2000
    t = np.arange(FS) / FS
    tono = np.sin(2 * np.pi * f * t)
    a, b = haz.onda_plana(tono, FS, d, theta)
    y = haz.retardo_y_suma(a, b, d, 30, FS)
    medida = np.std(y[2000:]) / np.std(tono[2000:])
    assert medida == pytest.approx(haz.patron(f, theta, d, 30), abs=0.01)


# ------------------------------------------------ VAD y MFCC
def test_vad_acierta_con_buena_snr(voz):
    s, m = voz
    for snr, minimo in ((20, 0.85), (10, 0.80)):
        x, _ = S.mezclar(s, S.ruido_blanco(len(s), semilla=14), snr)
        assert V.acierto(V.decidir(x), m) > minimo, snr


def test_vad_sigue_al_ruido_que_crece():
    x = S.ruido_blanco(FS * 6, 0.01) * np.linspace(1, 3, FS * 6)
    d = V.decidir(x)
    assert np.mean(d[len(d) // 3:]) < 0.05     # 9,5 dB más de ruido


def test_banco_mel():
    Mb = M.banco_mel()
    b = M.bordes()
    f = np.arange(M.NFFT // 2 + 1) * FS / M.NFFT
    dentro = (f >= b[1]) & (f <= b[-2])
    assert np.allclose(Mb.sum(0)[dentro], 1)    # dos filtros suman 1
    assert np.allclose(np.diff(M.hz_a_mel(b)), M.hz_a_mel(8000) / 27)
    assert M.hz_a_mel(1000) == pytest.approx(1000, abs=0.5)


def test_dct_ortonormal_y_c0():
    D = M.dct_matriz(M.NMEL, M.NMEL)
    assert np.allclose(D @ D.T, np.eye(M.NMEL))
    v = np.random.default_rng(15).normal(size=M.NMEL)
    assert np.allclose(D @ v, sfft.dct(v, type=2, norm="ortho"))


def test_mfcc_ganancia_solo_mueve_c0(voz):
    s, _ = voz
    c1 = M.mfcc(s)
    c2 = M.mfcc(4 * s)                          # +12 dB
    ok = np.all(np.isfinite(c1))
    assert ok
    voz_ = c1[:, 0] > np.percentile(c1[:, 0], 50)
    assert np.allclose(c2[voz_, 1:], c1[voz_, 1:], atol=1e-6)
    assert np.allclose(c2[voz_, 0] - c1[voz_, 0],
                       np.log(16) * np.sqrt(M.NMEL), atol=1e-6)


# ------------------------------------------------ C++ frente a Python
@pytest.mark.parametrize("modo", ["puerta", "sustraccion", "wiener"])
def test_cpp_reductor(arnes, voz, modo):
    s, _ = voz
    x, _ = S.mezclar(s, S.ruido_blanco(len(s)), 5)
    yc = correr(arnes, ["reductor", R.MODOS[modo]], x)
    yp = R.procesar(x, R.Parametros(modo=modo))
    assert np.max(np.abs(yc - yp)) < 1e-4
    assert S.snr_db(s, yc, R.RETARDO) == pytest.approx(
        S.snr_db(s, yp, R.RETARDO), abs=0.01)


@pytest.mark.parametrize("norm,mu,geigel", [(1, 0.5, 0), (0, 0.01, 0),
                                            (1, 0.5, 0.5)])
def test_cpp_nlms(arnes, norm, mu, geigel):
    rng = np.random.default_rng(16)
    L = 32
    h = planta(L)
    x = rng.normal(0, 0.3, 6000)
    d = np.convolve(x, h)[:6000] + 0.01 * rng.normal(size=6000)
    ec = correr(arnes, ["nlms", L, mu, norm, geigel, 100],
                np.column_stack([x, d]))
    ep, _, _ = A.nlms(x, d, L, mu, normalizado=bool(norm),
                      geigel=geigel or None, retencion=100)
    assert np.max(np.abs(ec - ep)) < 1e-4


def test_cpp_haz(arnes, voz):
    s, _ = voz
    x1, x2 = haz.onda_plana(s[:20000], FS, 0.04, -20)
    yc = correr(arnes, ["haz", 0.04, -20, FS], np.column_stack([x1, x2]))
    yp = haz.retardo_y_suma(x1, x2, 0.04, -20, FS)
    assert np.max(np.abs(yc - yp)) < 1e-5


def test_cpp_vad(arnes, voz):
    s, _ = voz
    x, _ = S.mezclar(s, S.ruido_blanco(len(s)), 10)
    assert np.array_equal(correr(arnes, ["vad", 256], x) > 0.5,
                          V.decidir(x))


def test_cpp_mfcc(arnes, voz):
    s, _ = voz
    cc = correr(arnes, ["mfcc", FS], s[:24000]).reshape(-1, 13)
    cp = M.mfcc(s[:24000])
    assert cc.shape == cp.shape
    assert np.max(np.abs(cc - cp)) < 1e-2      # log de float32


# ------------------------------------------------ órdenes y pasarela
@pytest.mark.parametrize("frase,valor", [
    ("Enciende la luz.", 100), ("¿Puedes apagar la lámpara?", 0),
    ("Pon la luz al 30 por ciento", 30), ("sube la luz", 75),
    ("Baja la luz", 25), ("No enciendas la luz", None),
    ("Enciende la tele", None), ("luz al cincuenta por ciento", None),
])
def test_ordenes(frase, valor):
    o = ordenes.interpretar(frase, actual=50)
    assert (o["valor"] if o else None) == valor


def wav_con_voz(snr=20):
    s, _ = S.voz_sintetica(3.0, semilla=17)
    x, _ = S.mezclar(s, S.ruido_blanco(len(s), semilla=18), snr)
    return audio.escribir_wav(np.round(x * 20000).astype("<i2"))


@pytest.fixture()
def servidor():
    t = P.TranscriptorSimulado(["Enciende la luz", "baja la luz",
                                "pon música"])
    p = P.Pasarela({"tok-1": "salon"}, t, reducir=True)
    srv = P.servidor(p, 0, "127.0.0.1")
    hilo = threading.Thread(target=srv.serve_forever, daemon=True)
    hilo.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}", t
    srv.shutdown()


def post(url, cuerpo, token="tok-1"):
    r = urllib.request.Request(url + "/v1/escucha", data=cuerpo,
                               method="POST", headers={
                                   "Content-Type": "audio/wav",
                                   "Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(r, timeout=10) as f:
            return f.status, json.loads(f.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def test_pasarela(servidor):
    url, t = servidor
    cod, r = post(url, wav_con_voz())
    assert cod == 200 and r["orden"] == "luz" and r["valor"] == 100
    # el silencio inicial de 0,5 s se recorta antes de transcribir
    assert t.recibidas[0] < 3.0 * FS - 0.2 * FS
    cod, r = post(url, wav_con_voz())
    assert r["valor"] == 75                    # baja desde 100
    cod, r = post(url, wav_con_voz())
    assert cod == 200 and r["orden"] is None   # «pon música»
    assert post(url, wav_con_voz(), token="malo")[0] == 401
    silencio = audio.escribir_wav(np.zeros(FS, "<i2"))
    assert post(url, silencio)[0] == 422
    assert len(t.recibidas) == 3               # ni silencio ni intrusos
