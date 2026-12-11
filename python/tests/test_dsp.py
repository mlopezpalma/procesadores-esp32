"""Pruebas del paquete dsp y de la cabecera C++ dsp_libro.h (capítulos
64 y 65).

1. Diseño: los filtros cumplen su especificación y las órdenes mínimas
   coinciden con las fórmulas del capítulo.
2. C++ frente a SciPy (g++ en el PC), con el error máximo acotado:
   - FIR float: cota de redondeo de float32;
   - FIR Q15: con los coeficientes cuantificados el error es ≤ 1/2 LSB,
     y frente a los ideales, ≤ 1/2 + Σ|Δh|·máx|x| LSB;
   - SOS float: cota de float32 por la ganancia L1 de la cascada;
   - SOS Q14: ≤ ½·Σ‖h_k‖₁ LSB (cota_error_sos_q14) frente a la cascada
     sin redondeos con los mismos coeficientes.
3. Respuesta al impulso, al escalón y en frecuencia del C++.
4. Goertzel, DTMF, autocorrelación, detector de voz y efectos: el C++
   da lo mismo que la referencia en Python.
5. Las cabeceras de coeficientes del repositorio están al día.

Se ejecutan con:  python -m pytest -q tests
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy import signal

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

from dsp import analisis, cabeceras, diseno, efectos, ponderacion  # noqa

LIB = AQUI.parent.parent / "lib" / "dsp_libro" / "src"
EPS32 = np.finfo(np.float32).eps
RNG = np.random.default_rng(64)


@pytest.fixture(scope="module")
def arnes(tmp_path_factory):
    gpp = shutil.which("g++")
    if gpp is None:
        pytest.skip("no hay g++ en este PC")
    exe = tmp_path_factory.mktemp("dsp") / "arnes_dsp"
    subprocess.run([gpp, "-O2", "-std=c++17", "-Wall", "-Werror",
                    "-I", str(LIB), str(AQUI / "arnes_dsp.cpp"),
                    "-o", str(exe)], check=True)
    return exe


def correr(exe, args, x, tmp=None, cast=float):
    entrada = "\n".join(repr(float(v)) if cast is float else str(int(v))
                        for v in x)
    r = subprocess.run([str(exe), *map(str, args)], input=entrada,
                       capture_output=True, text=True, check=True)
    return r.stdout.split()


def guarda(tmp_path, nombre, valores, entero=False):
    p = tmp_path / nombre
    p.write_text("\n".join(str(int(v)) if entero else repr(float(v))
                           for v in np.ravel(valores)))
    return p


def ruido(n=4000, amp=0.5):
    return np.clip(RNG.normal(0, amp / 3, n), -amp, amp)


# ------------------------------------------------------------ diseño
def test_remez_cumple_y_es_el_minimo():
    n, h = diseno.minimo_remez(3000, 4000, 16000, 0.1, 60)
    r, a = diseno.rizados(h, 3000, 4000, 16000)
    assert r <= 0.1 and a >= 60
    # con dos coeficientes menos ya no cumple
    dp = (10 ** (0.1 / 20) - 1) / (10 ** (0.1 / 20) + 1)
    h2 = diseno.fir_remez(n - 2, 3000, 4000, 16000,
                          peso_rechazo=dp / 10 ** (-60 / 20))
    r2, a2 = diseno.rizados(h2, 3000, 4000, 16000)
    assert r2 > 0.1 or a2 < 60
    assert np.allclose(h, h[::-1])            # simétrico: fase lineal


def test_kaiser_cumple_la_atenuacion():
    h = diseno.fir_kaiser(60, 3000, 4000, 16000)
    _, a = diseno.rizados(h, 3000, 4000, 16000)
    assert a >= 59.5            # la fórmula de Kaiser es empírica


def test_ordenes_iir_como_scipy():
    for fp, fsb, rp, rs in [(3000, 4000, 0.1, 60), (100, 200, 1, 40),
                            (1000, 1500, 0.5, 50)]:
        assert diseno.orden_butter(fp, fsb, 16000, rp, rs) == \
            signal.buttord(fp, fsb, rp, rs, fs=16000)[0]
        assert diseno.orden_cheby1(fp, fsb, 16000, rp, rs) == \
            signal.cheb1ord(fp, fsb, rp, rs, fs=16000)[0]


def test_escalado_conserva_la_respuesta():
    for fam in ("butter", "cheby1", "bessel"):
        s0 = getattr(signal, {"butter": "butter", "cheby1": "cheby1",
                              "bessel": "bessel"}[fam])
        args = (6, 0.5, 2000) if fam == "cheby1" else (6, 2000)
        ref = s0(*args, fs=16000, output="sos") if fam != "bessel" else \
            signal.bessel(6, 2000, fs=16000, output="sos", norm="delay")
        s = diseno.iir_sos(fam, 6, 2000, 16000, rizado_db=0.5)
        _, h1 = signal.sosfreqz(ref, worN=512)
        _, h2 = signal.sosfreqz(s, worN=512)
        assert np.allclose(h1, h2, atol=1e-9)
        assert diseno.estable(s)
        diseno.a_q14(s)          # cabe en Q14


def test_cookbook_puntos_clave():
    fs = 48000
    for tipo, f0, g, esperado in [("peaking", 1000, 6, 6.0),
                                  ("peaking", 1000, -12, -12.0),
                                  ("notch", 50, 0, -np.inf)]:
        s = diseno.biquad_rbj(tipo, f0, fs, 2.0, g)
        _, h = signal.sosfreqz(s[None, :], worN=[f0], fs=fs)
        db = 20 * np.log10(abs(h[0]) + 1e-300)
        assert (db < -100) if esperado == -np.inf else \
            abs(db - esperado) < 1e-6
    s = diseno.biquad_rbj("shelf_bajo", 200, fs, 0.7071, 9)
    _, h = signal.sosfreqz(s[None, :], worN=[1.0, 20000.0], fs=fs)
    assert abs(20 * np.log10(abs(h[0])) - 9) < 0.05
    assert abs(20 * np.log10(abs(h[1]))) < 0.05


def test_cookbook_cpp_igual(arnes):
    for k, tipo in enumerate(["paso_bajo", "paso_alto", "paso_banda",
                              "notch", "peaking", "shelf_bajo",
                              "shelf_alto"]):
        c = np.array(correr(arnes, ["cookbook", k, 1234, 48000, 1.3, 5.0],
                            []), dtype=float)
        ref = diseno.biquad_rbj(tipo, 1234, 48000, 1.3, 5.0)
        assert np.allclose(c, ref[[0, 1, 2, 4, 5]], rtol=2e-5, atol=2e-6)


# ------------------------------------------------- FIR frente a SciPy
def test_fir_f32_igual_que_lfilter(arnes, tmp_path):
    _, h = diseno.minimo_remez(3000, 4000, 16000, 0.1, 60)
    h32 = h.astype(np.float32)
    x = ruido().astype(np.float32)
    ruta = guarda(tmp_path, "h", h32)
    y = np.array(correr(arnes, ["fir_f32", ruta], x), dtype=float)
    ref = signal.lfilter(h32.astype(float), [1.0], x.astype(float))
    # cada suma acumula a lo sumo N redondeos de tamaño eps·Σ|h|·máx|x|
    cota = len(h) * EPS32 * np.sum(np.abs(h32)) * np.max(np.abs(x))
    assert np.max(np.abs(y - ref)) <= cota


def test_fir_q15_cota_de_medio_lsb(arnes, tmp_path):
    _, h = diseno.minimo_remez(3000, 4000, 16000, 0.1, 60)
    hq = diseno.a_q15(h)
    xq = np.round(ruido() * 32768).astype(np.int64)
    ruta = guarda(tmp_path, "hq", hq, 1)
    y = np.array(correr(arnes, ["fir_q15", ruta], xq, cast=int),
                 dtype=float)
    assert np.array_equal(y, diseno.fir_q15(xq, hq))      # bit a bit
    exacto = signal.lfilter(hq / 32768.0, [1.0], xq.astype(float))
    assert np.max(np.abs(y - exacto)) <= 0.5
    # frente a los coeficientes ideales: + Σ|Δh|·máx|x|
    ideal = signal.lfilter(h, [1.0], xq.astype(float))
    cota = 0.5 + np.sum(np.abs(hq / 32768.0 - h)) * np.max(np.abs(xq))
    assert np.max(np.abs(y - ideal)) <= cota


# ------------------------------------------------- IIR frente a SciPy
def ganancia_l1(sos, n=20000):
    imp = np.zeros(n)
    imp[0] = 1
    return np.sum(np.abs(signal.sosfilt(sos, imp)))


@pytest.mark.parametrize("fam", ["butter", "cheby1", "bessel"])
def test_sos_f32_igual_que_sosfilt(arnes, tmp_path, fam):
    s = diseno.iir_sos(fam, 4, 3500, 16000, rizado_db=0.5)
    c = s[:, [0, 1, 2, 4, 5]].astype(np.float32)
    x = ruido().astype(np.float32)
    ruta = guarda(tmp_path, "s", c)
    y = np.array(correr(arnes, ["sos_f32", ruta], x), dtype=float)
    ref = signal.sosfilt(diseno.sos_de_q14(c * 16384), x.astype(float))
    # redondeos de 5 operaciones por sección, de orden eps·máx|señal|,
    # amplificados como mucho por la ganancia L1 de cada sección en
    # adelante (cota holgada: suma de las L1 por 10 operaciones)
    l1 = sum(ganancia_l1(diseno.sos_de_q14(c[k:] * 16384))
             for k in range(len(c)))
    cota = 10 * EPS32 * l1 * max(1.0, np.max(np.abs(ref)))
    assert np.max(np.abs(y - ref)) <= cota


@pytest.mark.parametrize("fam", ["butter", "cheby1"])
def test_sos_q14_dentro_de_la_cota(arnes, tmp_path, fam):
    s = diseno.iir_sos(fam, 4, 3500, 16000, rizado_db=0.5)
    q = diseno.a_q14(s)
    xq = np.round(ruido(amp=0.4) * 32768).astype(np.int64)
    ruta = guarda(tmp_path, "q", q, 1)
    y = np.array(correr(arnes, ["sos_q14", ruta], xq, cast=int),
                 dtype=float)
    assert np.array_equal(y, diseno.biquad_q14(xq, q))     # bit a bit
    exacto = signal.sosfilt(diseno.sos_de_q14(q), xq.astype(float))
    assert np.max(np.abs(y - exacto)) <= diseno.cota_error_sos_q14(q)


def test_respuestas_impulso_escalon_frecuencia(arnes, tmp_path):
    s = diseno.iir_sos("butter", 4, 3500, 16000)
    c = s[:, [0, 1, 2, 4, 5]].astype(np.float32)
    ruta = guarda(tmp_path, "s", c)
    n = 1024
    imp = np.zeros(n)
    imp[0] = 1
    h = np.array(correr(arnes, ["sos_f32", ruta], imp), dtype=float)
    esc = np.array(correr(arnes, ["sos_f32", ruta], np.ones(n)),
                   dtype=float)
    assert np.allclose(h, signal.sosfilt(s, imp), atol=1e-6)
    assert np.allclose(esc, np.cumsum(h), atol=1e-5)     # escalón = Σh
    assert abs(esc[-1] - 1) < 1e-4               # ganancia en continua 1
    f = np.fft.rfftfreq(n, 1 / 16000)
    _, H = signal.sosfreqz(s, worN=f, fs=16000)
    assert np.allclose(np.abs(np.fft.rfft(h)), np.abs(H), atol=1e-5)


# ----------------------------------------------- coma fija y ciclos
def test_ciclo_limite_y_truncamiento():
    # polos en r = 0,99, 10 kHz/48 kHz: resonador muy agudo
    r, th = 0.99, 2 * np.pi * 0.05
    a1, a2 = -2 * r * np.cos(th), r * r
    assert diseno.ciclo_limite(a1, a2, redondeo="cercano") > 0
    assert diseno.ciclo_limite(a1, a2, redondeo="cero") == 0


def test_notch_q14_se_desplaza():
    s = diseno.biquad_rbj("notch", 50, 48000, 30)[None, :]
    z = np.angle(signal.sos2zpk(diseno.sos_de_q14(diseno.a_q14(s)))[0])
    f_cero = abs(z[0]) * 48000 / (2 * np.pi)
    assert abs(f_cero - 50) > 1       # en Q14 el cero ya no está en 50 Hz


# ------------------------------------------------------------- análisis
def test_goertzel_igual_que_dft(arnes):
    n, fs = 205, 8000
    x = ruido(n * 3)
    X = [np.abs(np.fft.fft(x[i:i + n])[18]) ** 2 for i in (0, n, 2 * n)]
    g = np.array(correr(arnes, ["goertzel", n, fs, 18 * fs / n], x),
                 dtype=float)
    assert np.allclose(g, X, rtol=1e-4)
    assert np.isclose(analisis.goertzel(x[:n], 18 * fs / n, fs), X[0])


def test_dtmf_todas_las_teclas(arnes):
    fs, n = 8000, 205
    x = np.concatenate([analisis.tono_dtmf(t, fs, n)
                        for t in analisis.TECLAS] + [ruido(n, 0.3)])
    salida = correr(arnes, ["dtmf", n, fs], x)
    assert "".join(salida) == analisis.TECLAS + "-"
    assert all(analisis.dtmf(x[i * n:(i + 1) * n], fs) == t
               for i, t in enumerate(analisis.TECLAS))


def test_dtmf_tolera_desvio_de_1_5_por_ciento():
    for t in "159D":
        assert analisis.dtmf(analisis.tono_dtmf(t, 8000, 205,
                                                desvio=0.015), 8000) == t


def test_autocorrelacion_afinador(arnes):
    fs, n = 16000, 2048
    t = np.arange(n) / fs
    for f0 in (82.41, 110.0, 196.0, 329.63, 440.0):
        x = sum(np.sin(2 * np.pi * k * f0 * t) / k for k in (1, 2, 3, 4))
        x += ruido(n, 0.05)
        cpp = float(correr(arnes, ["tono", n, fs, 70, 1000], x)[0])
        py = analisis.tono_autocorrelacion(x, fs, 70, 1000)
        assert abs(cpp - f0) / f0 < 0.002 and abs(py - f0) / f0 < 0.002


def test_detector_de_voz(arnes):
    fs, n = 16000, 320
    t = np.arange(n * 10) / fs
    silencio = ruido(n * 10, 0.002)
    voz = 0.3 * np.sin(2 * np.pi * 200 * t) * (1 + 0.5 * np.sin(
        2 * np.pi * 3 * t))
    blanco = ruido(n * 10, 0.3)
    x = np.concatenate([silencio, voz, blanco])
    v = np.array(correr(arnes, ["vad", n], x), dtype=float)
    assert not v[:10].any()
    assert v[10:20].all()
    assert not v[28:].any()    # tras la retención de 8 bloques


# --------------------------------------------------------------- efectos
def test_efectos_cpp_igual_que_python(arnes):
    fs = 48000
    x = ruido(6000, 0.8)
    pares = [
        (["recorte"], efectos.recorte_suave(x * 1.5), x * 1.5),
        (["eco", 700, 0.5, 0.6], efectos.eco(x, 700, 0.5, 0.6), x),
        (["tremolo", 5, fs, 0.7], efectos.tremolo(x, 5, fs, 0.7), x),
        (["compresor", -20, 4, 6, 0.005, 0.1, fs],
         efectos.compresor(x, -20, 4, 6, 0.005, 0.1, fs), x),
    ]
    for args, ref, ent in pares:
        y = np.array(correr(arnes, args, ent), dtype=float)
        assert np.max(np.abs(y - ref)) < 2e-4, args[0]


def test_schroeder_t60(arnes):
    fs, t60 = 16000, 1.0
    d = [557, 593, 641, 677, 113, 37]        # primos entre sí
    imp = np.zeros(int(1.2 * fs))
    imp[0] = 1
    h = np.array(correr(arnes, ["schroeder", fs, t60, *d], imp),
                 dtype=float)
    ref = efectos.schroeder(imp, fs, t60, d)
    assert np.max(np.abs(h - ref)) < 1e-5
    assert abs(efectos.t60_medido(ref, fs) - t60) / t60 < 0.15


def test_curva_compresor_empalma():
    T, R, W = -20, 4, 6
    x = np.linspace(-60, 0, 6001)
    y = efectos.curva_compresor(x, T, R, W)
    dy = np.diff(y) / np.diff(x)
    assert np.max(np.abs(np.diff(dy))) < 0.01        # pendiente continua
    assert np.isclose(efectos.curva_compresor(0, T, R, W), T + 20 / R)


# ------------------------------------------------- ponderación A
def test_ponderacion_a_valores():
    f = np.array([1000.0])
    assert abs(ponderacion.a_analitica(f)[0]) < 0.002
    # a 48 kHz, el filtro digital sigue a la norma dentro de 0,1 dB
    # hasta 4 kHz (la bilineal comprime lo que se acerca a fs/2)
    err = ponderacion.error_digital(48000, [31.5, 100, 1000, 4000])
    assert np.max(np.abs(err)) < 0.1


# ----------------------------------------------- cabeceras al día
@pytest.mark.parametrize("clave", list(cabeceras.DESTINOS))
def test_cabeceras_al_dia(clave):
    ruta, f = cabeceras.DESTINOS[clave]
    assert (cabeceras.REPO / ruta).read_text(encoding="utf-8") == f()


def test_cabecera_compila_con_gpp(tmp_path):
    gpp = shutil.which("g++")
    if gpp is None:
        pytest.skip("no hay g++")
    for ruta, _ in cabeceras.DESTINOS.values():
        fuente = tmp_path / "c.cpp"
        fuente.write_text(f'#include "{cabeceras.REPO / ruta}"\n'
                          "int main() { return 0; }\n")
        subprocess.run([gpp, "-std=c++17", "-Wall", "-Werror", "-c",
                        str(fuente), "-o", str(tmp_path / "c.o")],
                       check=True)


# ----------------------------------------- audio por UDP (65e)
def test_receptor_udp_con_perdidas(tmp_path):
    import socket
    import threading
    import wave

    from dsp import receptor_audio as ra
    fs = 16000
    t = np.arange(ra.N * 40) / fs
    x = np.round(8000 * np.sin(2 * np.pi * 440 * t)).astype(np.int16)
    rx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    rx.bind(("127.0.0.1", 0))
    puerto = rx.getsockname()[1]

    def esp32_simulado():          # pierde el paquete 7 y el 8
        tx = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        for k in range(40):
            if k not in (7, 8):
                tx.sendto(ra.codifica(65530 + k, fs,
                                      x[k * ra.N:(k + 1) * ra.N]),
                          ("127.0.0.1", puerto))
        tx.close()
    hilo = threading.Thread(target=esp32_simulado)
    hilo.start()
    r = ra.escucha(puerto, 40 * ra.N / fs, sock=rx)
    hilo.join()
    rx.close()
    y = r.senal()
    assert r.perdidos == 2 and r.fs == fs
    assert len(y) == len(x)                      # el hueco se rellena
    bien = np.ones(len(x), bool)
    bien[7 * ra.N:9 * ra.N] = False
    assert np.array_equal(y[bien], x[bien])
    assert not y[~bien].any()
    ra.guarda_wav(tmp_path / "a.wav", y, fs)
    with wave.open(str(tmp_path / "a.wav")) as w:
        assert w.getframerate() == fs and w.getnframes() == len(x)
    tt, ff, db = ra.espectrograma(y, fs)
    fila = int(np.argmax(db[:, 2]))
    assert abs(ff[fila] - 440) <= fs / 512         # el tono, a 440 Hz


def test_paquete_ajeno_se_ignora():
    from dsp import receptor_audio as ra
    assert ra.decodifica(b"XX" + bytes(10)) is None
    r = ra.Receptor()
    assert not r.recibe(b"hola")
