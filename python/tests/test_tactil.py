"""Pruebas de la calibración táctil, los gestos y los buses de pantalla (capítulos 36 y 37).

1. Con un panel simulado (girado, escalado, desplazado y con el eje y invertido),
   tres puntos recuperan la transformación exacta y el error en toda la pantalla es < 0,5 px.
2. Con ruido en los toques, los mínimos cuadrados con 9 puntos mejoran a los 3 puntos.
3. Tres puntos alineados se rechazan.
4. El reconocedor de gestos distingue toque, pulsación larga, arrastre y los cuatro
   deslizamientos, y el antirrebote ignora los cortes de una muestra.
5. calibracion.h y gestos.h del proyecto 36a, compilados con g++, dan lo mismo que Python.
6. El programa de línea de órdenes lee las líneas CAL que imprime el ESP32.
7. Las cuentas de fotogramas por segundo cumplen sus casos límite.
8. Los archivos del puerto LVGL copiados en los proyectos 37x son idénticos a los de 37a.

Se ejecutan con:  python -m pytest -q tests
"""
from __future__ import annotations

import random
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

from tactil import buses, calibracion as cal, gestos as G  # noqa: E402

PROY = AQUI.parent.parent / "proyectos"
SRC36 = PROY / "36a-cyd-resistiva" / "src"


def tres_puntos(panel=cal.PanelSimulado()):
    obj = cal.puntos_objetivo(320, 240)
    return [panel.crudo(*p) for p in obj], obj


def test_tres_puntos_recuperan_la_transformacion():
    panel = cal.PanelSimulado()
    crudos, pantalla = tres_puntos(panel)
    k = cal.afin_tres_puntos(crudos, pantalla)
    peor = 0.0
    for xs in range(0, 321, 20):
        for ys in range(0, 241, 20):
            u, v = k.aplicar(*panel.crudo(xs, ys))
            peor = max(peor, abs(u - xs), abs(v - ys))
    assert peor < 0.5
    # el eje y invertido sale como coeficiente e negativo
    assert k.e < 0 and k.a > 0


def test_minimos_cuadrados_reducen_el_ruido():
    panel, rnd = cal.PanelSimulado(), random.Random(7)
    obj9 = [(x, y) for x in (32, 160, 288) for y in (24, 120, 216)]
    err3, err9 = [], []
    for _ in range(200):
        ruido = lambda p: (p[0] + rnd.gauss(0, 25), p[1] + rnd.gauss(0, 25))  # noqa: E731
        c9 = [ruido(panel.crudo(*p)) for p in obj9]
        k9 = cal.afin_minimos_cuadrados(c9, obj9)
        k3 = cal.afin_tres_puntos([c9[0], c9[5], c9[7]], [obj9[0], obj9[5], obj9[7]])
        prueba = [(x, y) for x in range(20, 320, 50) for y in range(20, 240, 50)]
        err3.append(cal.error_rms(k3, [panel.crudo(*p) for p in prueba], prueba))
        err9.append(cal.error_rms(k9, [panel.crudo(*p) for p in prueba], prueba))
    assert sum(err9) < 0.8 * sum(err3)


def test_puntos_alineados_se_rechazan():
    with pytest.raises(ValueError):
        cal.afin_tres_puntos([(100, 100), (200, 200), (300, 300)], [(0, 0), (1, 1), (2, 2)])


@pytest.mark.parametrize("x1,y1,esperado", [(260, 120, G.DERECHA), (60, 120, G.IZQUIERDA),
                                            (160, 30, G.ARRIBA), (160, 210, G.ABAJO)])
def test_deslizamientos(x1, y1, esperado):
    ev = G.procesar(G.trazo(0, 160, 120, x1, y1, 150))
    assert ev[-1][1] == esperado and ev[0][1] == G.ARRASTRE


def test_toque_larga_y_arrastre_lento():
    assert [e for _, e in G.procesar(G.trazo(0, 50, 50, 52, 51, 120))] == [G.TOQUE]
    assert [e for _, e in G.procesar(G.trazo(0, 50, 50, 50, 50, 900))] == [G.LARGA]
    # 100 px en 2 s: 0,05 px/ms, demasiado lento para deslizamiento
    assert [e for _, e in G.procesar(G.trazo(0, 50, 50, 150, 50, 2000))] == [G.ARRASTRE]


def test_antirrebote():
    # cortes de dos muestras (20 ms): más cortos que SOLTAR_MS
    con_cortes = G.trazo(0, 50, 50, 51, 50, 200, cortes=(50, 60, 100, 110, 150, 160))
    assert [e for _, e in G.procesar(con_cortes)] == [G.TOQUE]
    # sin antirrebote serían cuatro toques: lo comprobamos con SOLTAR_MS = 0
    g, n = G.Gestos(), 0
    viejo, G.SOLTAR_MS = G.SOLTAR_MS, 0
    try:
        for t, toca, x, y in con_cortes:
            n += g.actualizar(t, toca, x, y) == G.TOQUE
    finally:
        G.SOLTAR_MS = viejo
    assert n == 4


@pytest.mark.skipif(shutil.which("g++") is None, reason="sin g++")
def test_cpp_igual_que_python(tmp_path):
    exe = tmp_path / "arnes_tactil"
    subprocess.run(["g++", "-std=c++17", "-O1", "-I", str(SRC36), str(AQUI / "arnes_tactil.cpp"),
                    "-o", str(exe)], check=True)
    rnd = random.Random(3)
    entrada, esperado = [], []
    for _ in range(20):
        panel = cal.PanelSimulado(angulo_grados=rnd.uniform(-5, 5), origen_x=rnd.uniform(100, 400))
        cr, pa = tres_puntos(panel)
        entrada.append("C " + " ".join(f"{v:.3f}" for p in cr for v in p) + " "
                       + " ".join(str(v) for p in pa for v in p))
        esperado.append(cal.afin_tres_puntos([(round(x, 3), round(y, 3)) for x, y in cr], pa))
    muestras = (G.trazo(0, 160, 120, 270, 125, 150) + G.trazo(1000, 50, 50, 50, 50, 900)
                + G.trazo(3000, 40, 40, 41, 40, 200, cortes=(60, 70, 120)) + G.trazo(4000, 160, 200, 160, 40, 200))
    entrada += [f"G {t} {int(toca)} {x} {y}" for t, toca, x, y in muestras]
    salida = subprocess.run([str(exe)], input="\n".join(entrada) + "\n", capture_output=True,
                            text=True, check=True).stdout.split("\n")
    for k, linea in zip(esperado, salida[:20]):
        v = [float(x) for x in linea.split()]
        ref = [k.a, k.b, k.c, k.d, k.e, k.f]
        assert all(abs(a - b) <= 1e-4 * max(1.0, abs(b)) for a, b in zip(v, ref))
    g = G.Gestos()
    py = [g.actualizar(t, toca, x, y) for t, toca, x, y in muestras]
    assert [int(x) for x in salida[20:20 + len(muestras)]] == py


def test_linea_de_ordenes(tmp_path, capsys):
    cr, pa = tres_puntos()
    arch = tmp_path / "captura.txt"
    arch.write_text("arranque\n" + "".join(f"CAL {i} {p[0]} {p[1]} {c[0]:.1f} {c[1]:.1f}\n"
                                             for i, (p, c) in enumerate(zip(pa, cr))), encoding="utf-8")
    assert cal.main([str(arch)]) == 0
    out = capsys.readouterr().out
    assert "constexpr Afin CALIBRACION = {" in out and "error en los puntos = 0.0" in out


def test_buses_casos_limite():
    # doblar el reloj dobla los fotogramas; sin porches el RGB es como un SPI de 16 bits en paralelo
    assert buses.fps_spi(320, 240, 80e6) == pytest.approx(2 * buses.fps_spi(320, 240, 40e6))
    assert buses.fps_rgb(800, 480, 16e6, 0, 0, 0, 0, 0, 0) == pytest.approx(16e6 / (800 * 480))
    assert buses.fps_i80(320, 170, 10e6, bits_bus=16) == pytest.approx(10e6 / (320 * 170))
    assert buses.fps_spi(320, 240, 40e6) == pytest.approx(32.552, rel=1e-3)


def test_puerto_lvgl_identico():
    base = PROY / "37a-lvgl-base" / "src"
    if not base.exists():
        pytest.skip("37a aún no existe")
    for p in sorted(PROY.glob("37[b-z]-*")):
        for nombre in ("lv_puerto.cpp", "lv_puerto.h", "pines.h", "pantalla.h", "xpt2046.h", "calibracion.h"):
            if (p / "src" / nombre).exists():
                assert (p / "src" / nombre).read_bytes() == (base / nombre).read_bytes(), f"{p.name}/{nombre}"
        assert (p / "include" / "lv_conf.h").read_bytes() == (base.parent / "include" / "lv_conf.h").read_bytes()


def test_simulador_lvgl_capturas(tmp_path):
    exe = AQUI.parent.parent / "apps" / "lvgl-simulador" / "build" / "capturas"
    if not exe.exists():
        pytest.skip("simulador sin compilar (figuras/37_simulador.py lo compila)")
    subprocess.run([str(exe), str(tmp_path)], check=True, capture_output=True)
    a = (tmp_path / "termostato-principal.ppm").read_bytes()
    b = (tmp_path / "termostato-ajustes.ppm").read_bytes()
    assert len(a) == len(b) > 320 * 240 * 3 and a != b


def test_doble_toque_ejercicio_36_9():
    dos = G.trazo(0, 50, 50, 50, 50, 60) + G.trazo(200, 52, 50, 52, 50, 60)
    assert [e for _, e in G.doble_toque(dos)] == [G.TOQUE, G.DOBLE]
    lejos = G.trazo(0, 50, 50, 50, 50, 60) + G.trazo(800, 52, 50, 52, 50, 60)
    assert [e for _, e in G.doble_toque(lejos)] == [G.TOQUE, G.TOQUE]


@pytest.mark.skipif(shutil.which("g++") is None, reason="sin g++")
def test_minimos_cuadrados_cpp_ejercicio_36_13(tmp_path):
    sol = AQUI.parent.parent / "soluciones" / "36-e13-minimos-cuadrados" / "src"
    fuente = tmp_path / "arnes_mc.cpp"
    fuente.write_text('#include <cstdio>\n#include "calibracion_mc.h"\nint main(){int n;std::scanf("%d",&n);'
                      'float a[4][16];for(int i=0;i<n;i++)std::scanf("%f %f %f %f",&a[0][i],&a[1][i],&a[2][i],&a[3][i]);'
                      'Afin k;if(!calcularAfinMC(n,a[0],a[1],a[2],a[3],k))return 1;'
                      'std::printf("%.9g %.9g %.9g %.9g %.9g %.9g",k.a,k.b,k.c,k.d,k.e,k.f);}', encoding="utf-8")
    exe = tmp_path / "arnes_mc"
    subprocess.run(["g++", "-std=c++17", "-I", str(sol), str(fuente), "-o", str(exe)], check=True)
    panel, rnd = cal.PanelSimulado(), random.Random(5)
    pts = [(32, 24), (288, 24), (32, 216), (288, 216), (160, 120)]
    cr = [(x + rnd.gauss(0, 20), y + rnd.gauss(0, 20)) for x, y in (panel.crudo(*p) for p in pts)]
    entrada = "5\n" + "\n".join(f"{c[0]:.3f} {c[1]:.3f} {p[0]} {p[1]}" for c, p in zip(cr, pts))
    v = [float(x) for x in subprocess.run([str(exe)], input=entrada, capture_output=True, text=True,
                                          check=True).stdout.split()]
    k = cal.afin_minimos_cuadrados([(round(x, 3), round(y, 3)) for x, y in cr], pts)
    for a, b in zip(v, [k.a, k.b, k.c, k.d, k.e, k.f]):
        assert abs(a - b) <= 1e-3 * max(1.0, abs(b))
