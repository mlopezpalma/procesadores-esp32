"""Capítulo 8 — Los dos núcleos: números del texto.

Ley de Amdahl, reparto de carga del Mandelbrot del caso 1 (se cuenta
el trabajo de cada fila con las mismas fórmulas que el programa), y
tamaños, periodos y caudales de los casos 2 a 9. Imprime un único JSON
{clave: texto ya formateado}. Los datos del chip salen de
investigacion/variantes.json; las hipótesis están en cada bloque.
"""
import json
import math
from pathlib import Path

VARIANTES = Path(__file__).resolve().parents[2] / "investigacion" / "variantes.json"


def f(x, dec=2):
    """Número con coma decimal y separador de miles con espacio fino."""
    s = f"{x:,.{dec}f}".replace(",", " ").replace(".", ",")
    return s


def amdahl(p, n):
    """Aceleración de Amdahl con fracción paralela p y n núcleos."""
    return 1.0 / ((1.0 - p) + p / n)


R = {}

# --- Ley de Amdahl (N = 2) ---------------------------------------------
for p in (0.5, 0.8, 0.9, 0.95, 0.99, 1.0):
    clave = f"{round(p * 100):d}"
    R[f"s2_p{clave}"] = "≈ " + f(amdahl(p, 2)) if p < 1 else f(amdahl(p, 2))
    R[f"efic2_p{clave}"] = f"≈ {round(100 * amdahl(p, 2) / 2):d} %"
for p in (0.9, 0.95, 0.99):
    R[f"sinf_p{round(p * 100):d}"] = f(1 / (1 - p), 0)
    R[f"s4_p{round(p * 100):d}"] = "≈ " + f(amdahl(p, 4))
    R[f"s8_p{round(p * 100):d}"] = "≈ " + f(amdahl(p, 8))
# Inversa: p a partir de una aceleración medida S con N = 2.
for s in (1.6, 1.8, 1.9):
    p = (1 - 1 / s) / (1 - 1 / 2)
    R[f"p_de_s{str(s).replace('.', '')}"] = "≈ " + f(p, 3)
# Ejemplo resuelto: parte serie de 12 ms en un trabajo de 200 ms.
t1, ts = 200.0, 12.0
p = 1 - ts / t1
R["ej_p"] = f(p, 2)
R["ej_s2"] = "≈ " + f(amdahl(p, 2))
R["ej_t2"] = "≈ " + f(ts + (t1 - ts) / 2, 0) + " ms"
# Trabajo corto: 1 ms con 0,06 ms serie y 0,1 ms de coste de reparto
# (crear dos tareas y esperarlas; supuesto, se mide en el caso 1).
tc, tsc, coste = 1.0, 0.06, 0.1
R["corto_s2_sin"] = "≈ " + f(tc / (tsc + (tc - tsc) / 2))
R["corto_s2_con"] = "≈ " + f(tc / (tsc + (tc - tsc) / 2 + coste))

# --- Caso 1: reparto del Mandelbrot (mismas fórmulas que main.cpp) ----
ANCHO, ALTO, ITER = 160, 120, 200


def fila(fl):
    cy = -0.2 + 1.4 * fl / ALTO
    suma = 0
    for c in range(ANCHO):
        cx = -2.2 + 3.0 * c / ANCHO
        x = y = 0.0
        n = 0
        while n < ITER and x * x + y * y < 4.0:
            x, y = x * x - y * y + cx, 2.0 * x * y + cy
            n += 1
        suma += n
    return suma


trabajo = [fila(i) for i in range(ALTO)]
total = sum(trabajo)
arriba, abajo = sum(trabajo[: ALTO // 2]), sum(trabajo[ALTO // 2:])
par, impar = sum(trabajo[0::2]), sum(trabajo[1::2])
R["mandel_iter_total"] = f(total, 0)
R["mandel_frac_mitad1"] = f"≈ {round(100 * arriba / total):d} %"
R["mandel_frac_mitad2"] = f"≈ {round(100 * abajo / total):d} %"
R["mandel_s_bloques"] = "≈ " + f(total / max(arriba, abajo))
R["mandel_s_alterno"] = "≈ " + f(total / max(par, impar))
R["mandel_puntos"] = f(ANCHO * ALTO, 0)

# --- Caso 1: criba y FFT --------------------------------------------------
LIM2 = 2_000_000
cr = bytearray([1]) * LIM2
cr[0] = cr[1] = 0
for i in range(2, int(LIM2 ** 0.5) + 1):
    if cr[i]:
        cr[i * i::i] = bytearray(len(range(i * i, LIM2, i)))
R["primos_2m"] = f(sum(cr), 0)
R["raiz_2m"] = "≈ " + f(LIM2 ** 0.5, 1)
R["criba_base"] = f(sum(1 for n in range(2, 1415)
                        if all(n % d for d in range(2, int(n ** 0.5) + 1))), 0)
R["s2_p99_criba"] = R["s2_p99"]
NFFT, BLOQ = 1024, 128
R["fft_mariposas"] = f(NFFT // 2 * int(math.log2(NFFT)), 0)
R["fft_bloques_nucleo"] = f(BLOQ // 2, 0)

# --- Caso 2: muestreo a 10 kHz -------------------------------------------
fs = 10_000
R["periodo_us"] = f(1e6 / fs, 0) + " µs"
R["ciclos_periodo_240"] = f(240e6 / fs, 0)
R["ciclos_periodo_160"] = f(160e6 / fs, 0)
R["muestras_por_tick"] = f(fs / 1000, 0)          # tick de 1 ms (CONFIG_FREERTOS_HZ = 1000)
R["muestras_2s"] = f(2 * fs, 0)
# Error de una FFT de 1 kHz con jitter σ: SNR ≈ -20·log10(2π·f·σ).
for sig in (1e-6, 5e-6, 20e-6):
    snr = -20 * math.log10(2 * math.pi * 1000 * sig)
    R[f"snr_jitter_{round(sig * 1e6)}us"] = "≈ " + f(snr, 0) + " dB"

# --- Caso 3: pipeline (tiempos de etapa SUPUESTOS para el ejemplo) ------
ts_, tf_, te_ = 0.4, 1.2, 0.5   # ms por bloque: sensor, filtro, envío
c1 = 1000 / (ts_ + tf_ + te_)
c2 = 1000 / max(ts_ + te_, tf_)
R["pipe_t0"] = f(ts_ + te_, 1) + " ms"
R["pipe_t1"] = f(tf_, 1) + " ms"
R["pipe_c1"] = "≈ " + f(c1, 0) + " bloques/s"
R["pipe_c2"] = "≈ " + f(c2, 0) + " bloques/s"
R["pipe_s"] = "≈ " + f(c2 / c1)
R["pipe_muestras2"] = "≈ " + f(c2 * 256 / 1000, 0) + " k muestras/s"
R["pipe_c2_ideal"] = "≈ " + f(2000 / (ts_ + tf_ + te_), 0) + " bloques/s"

# --- Caso 4: interfaz ----------------------------------------------------
R["fb_pixeles"] = f(240 * 135, 0)
R["fb_bytes"] = f(240 * 135 * 2, 0) + " B"
R["fb_kib"] = "≈ " + f(240 * 135 * 2 / 1024, 1) + " KiB"
R["fps_30_ms"] = "≈ " + f(1000 / 30, 1) + " ms"
R["pasos_por_fotograma_30"] = "≈ " + f(1000 / 30, 0)

# --- Caso 5: audio -------------------------------------------------------
FS, N, TAPS = 48_000, 256, 96
R["audio_bloque_ms"] = "≈ " + f(1000 * N / FS) + " ms"
R["audio_bloques_s"] = f(FS / N, 1)
R["audio_resolucion"] = f(FS / N, 1) + " Hz"
R["audio_bin_1k"] = f(round(1000 / (FS / N)), 0)
R["audio_pico_1k"] = f(round(1000 / (FS / N)) * FS / N, 1) + " Hz"
R["audio_mac_bloque"] = f(TAPS * N, 0)
R["audio_mac_s"] = "≈ " + f(TAPS * N * FS / N / 1e6, 1) + " millones de MAC/s"

# --- Caso 6: red neuronal ------------------------------------------------
capas = [(64, 128), (128, 64), (64, 8)]
params = sum(e * s + s for e, s in capas)
macs = sum(e * s for e, s in capas)
R["nn_parametros"] = f(params, 0)
R["nn_kib"] = "≈ " + f(params * 4 / 1024, 1) + " KiB"
R["nn_macs"] = f(macs, 0)

# --- Caso 7: cámara ------------------------------------------------------
R["qvga_pixeles"] = f(320 * 240, 0)
R["qvga_bytes"] = f(320 * 240, 0) + " B"
R["qvga_doble"] = f(2 * 320 * 240, 0) + " B"
R["qvga_rgb565"] = f(320 * 240 * 2, 0) + " B"

# --- Caso 8: carrera -----------------------------------------------------
R["carrera_esperado"] = f(2 * 200_000, 0)

# --- Caso 9: modelo ingenuo «núcleos × MHz» desde variantes.json ---------
datos = {d["variante"]: d for d in json.loads(VARIANTES.read_text(encoding="utf-8"))}
base = datos["ESP32-C3"]["nucleos"]["valor"] * datos["ESP32-C3"]["frecuencia_max"]["valor"]
for v in ("ESP32", "ESP32-S3", "ESP32-C3", "ESP32-C6"):
    nm = datos[v]["nucleos"]["valor"] * datos[v]["frecuencia_max"]["valor"]
    k = v.replace("ESP32-", "").replace("ESP32", "esp32").lower()
    R[f"mhz_nucleo_{k}"] = f(nm, 0)
    R[f"rel_c3_{k}"] = "≈ " + f(nm / base, 1)
# π(300 000): primos menores que el límite del caso 9.
LIM = 300_000
criba = bytearray([1]) * LIM
criba[0] = criba[1] = 0
for i in range(2, int(LIM ** 0.5) + 1):
    if criba[i]:
        criba[i * i::i] = bytearray(len(range(i * i, LIM, i)))
R["primos_300k"] = f(sum(criba), 0)

# --- Soluciones de los ejercicios (soluciones/08.md) ---------------------
# Ej. 1: T1 = 80 ms, serie 6 ms.
p1 = 1 - 6 / 80
R["e1_p"] = f(p1, 3)
R["e1_s"] = "≈ " + f(amdahl(p1, 2))
R["e1_t2"] = f(6 + 74 / 2, 0) + " ms"
# Ej. 2: p para S = 1,9 y 1,99.
R["e2_p19"] = "≈ " + f((1 - 1 / 1.9) / 0.5, 3)
R["e2_p199"] = "≈ " + f((1 - 1 / 1.99) / 0.5, 4)
# Ej. 3: T1 = 150, T2 = 84.
s3 = 150 / 84
R["e3_s"] = "≈ " + f(s3)
R["e3_efic"] = f"≈ {round(100 * s3 / 2):d} %"
R["e3_p"] = "≈ " + f((1 - 1 / s3) / 0.5, 2)
# Ej. 5: ventana simétrica de -1,2 a 1,2.
def fila_sim(fl):
    cy = -1.2 + 2.4 * fl / ALTO
    suma = 0
    for c in range(ANCHO):
        cx = -2.2 + 3.0 * c / ANCHO
        x = y = 0.0
        n = 0
        while n < ITER and x * x + y * y < 4.0:
            x, y = x * x - y * y + cx, 2.0 * x * y + cy
            n += 1
        suma += n
    return suma
tsim = [fila_sim(i) for i in range(ALTO)]
a5, b5 = sum(tsim[:ALTO // 2]), sum(tsim[ALTO // 2:])
R["e5_frac1"] = f"≈ {round(100 * a5 / (a5 + b5)):d} %"
R["e5_s_bloques"] = "≈ " + f((a5 + b5) / max(a5, b5))
# Ej. 7: repartos del pipeline con 0,4 / 1,2 / 0,5 ms.
R["e7_c_sf"] = "≈ " + f(1000 / max(ts_ + tf_, te_), 0) + " bloques/s"
R["e7_c_s"] = "≈ " + f(1000 / max(ts_, tf_ + te_), 0) + " bloques/s"
R["e7_t_sf"] = f(ts_ + tf_, 1) + " ms"
R["e7_t_fe"] = f(tf_ + te_, 1) + " ms"
# Ej. 10: lazo de 0,6 ms a 500 Hz.
R["e10_carga"] = f"{round(100 * 0.6e-3 * 500):d} %"
R["e10_periodo"] = f(1000 / 500, 0) + " ms"
R["e10_jitter"] = f(0.05 * 1e6 / 500, 0) + " µs"
# Ej. 12: trabajo de 2 ms, serie 0,1 ms, coste de reparto 0,15 ms.
T, ser, cst = 2.0, 0.1, 0.15
R["e12_sin"] = "≈ " + f(T / (ser + (T - ser) / 2))
R["e12_con"] = "≈ " + f(T / (ser + (T - ser) / 2 + cst))
fs_ = ser / T                       # fracción serie: 5 %
k = 1.8
t_min = k * cst / (1 - k * (fs_ + (1 - fs_) / 2))
R["e12_tmin"] = "≈ " + f(t_min, 1) + " ms"
# Ej. 13: captura 120 µs, FIR 900 µs, FFT 350 µs.
c13, f13, x13 = 120.0, 900.0, 350.0
rep = {"FIR solo": max(c13 + x13, f13), "FFT sola": max(c13 + f13, x13), "captura sola": max(f13 + x13, c13)}
for nombre, v in rep.items():
    R["e13_" + nombre.split()[0].lower()] = f(v, 0) + " µs"
R["e13_suma"] = f(c13 + f13 + x13, 0) + " µs"
llegan = 48000 / 256
R["e13_f1"] = "≈ " + f(1e6 / ((c13 + f13 + x13) * llegan))
R["e13_f2"] = "≈ " + f(1e6 / (min(rep.values()) * llegan))

# --- Caso 10: exploración en el núcleo 1 y comunicaciones en el 0 (08j) ---
T10 = 1.0                                   # ciclo de 1 ms
R["c10_ciclos"] = f"{round(5 / (T10 / 1000)):,}".replace(",", " ")   # 5 s por escenario
R["c10_publicada"] = f"{1 + 1 + 2} bytes"   # struct Publicada: dos uint8_t y un uint16_t
# Una orden que llega en un instante cualquiera espera, como mucho, un ciclo entero hasta que la
# recoge el principio del ciclo siguiente, y después lo que tarda ese ciclo en escribir las salidas
# (se desprecia lo que va del aviso a la recogida del buzón).
R["c10_espera_max"] = f(T10, 0) + " ms"
d18 = 0.3
R["e18_max"] = "≈ " + f(T10 + d18, 1) + " ms"
R["e18_min"] = "≈ " + f(d18, 1) + " ms"
R["e18_media"] = "≈ " + f(T10 / 2 + d18, 1) + " ms"

print(json.dumps(R, ensure_ascii=False))
