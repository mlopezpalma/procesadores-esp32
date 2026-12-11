"""Pruebas del capítulo 61: protocolo de líneas, escritura por lotes,
lectura, análisis con pandas y el codificador C++ del proyecto 61a.

No hace falta InfluxDB: series.servidor_simulado acepta el protocolo
de líneas por /api/v2/write y contesta consultas sencillas.
"""
from __future__ import annotations

import gzip
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

from series import analisis, dimensionado  # noqa: E402
from series.escribir import ErrorInflux, Escritor, \
    escribir_con_cliente_oficial  # noqa: E402
from series.leer import flux, leer_con_cliente_oficial, \
    leer_http  # noqa: E402
from series.protocolo_lineas import Entero, analizar, \
    analizar_lote, linea  # noqa: E402
from series.servidor_simulado import ServidorSimulado  # noqa: E402

SRC61 = AQUI.parent.parent / "proyectos" / "61a-influx-por-lotes"


# --- 1. Protocolo de líneas -------------------------------------------
@pytest.mark.parametrize("medida, etiquetas, campos, esperado", [
    ("ambiente", {"placa": "a1"}, {"temp": 21.5},
     "ambiente,placa=a1 temp=21.5"),
    ("sala de estar", {}, {"t": 1.0}, r"sala\ de\ estar t=1.0"),
    ("a,b", {}, {"t": 1.0}, r"a\,b t=1.0"),
    ("m=1", {}, {"t": 1.0}, "m=1 t=1.0"),       # = no se escapa aquí
    ("m", {"sala": "cocina, 1.º"}, {"t": 1.0},
     r"m,sala=cocina\,\ 1.º t=1.0"),
    ("m", {"k=x": "a=b"}, {"t": 1.0}, r"m,k\=x=a\=b t=1.0"),
    ("m", {}, {"nota": 'dijo "hola"'}, r'm nota="dijo \"hola\""'),
    ("m", {}, {"ruta": "C:\\datos"}, r'm ruta="C:\\datos"'),
    ("m", {}, {"txt": "a, b=c"}, 'm txt="a, b=c"'),  # dentro: tal cual
    ("m", {}, {"n": 7, "u": Entero(7), "ok": False},
     "m n=7i,u=7u,ok=false"),
])
def test_escapado(medida, etiquetas, campos, esperado):
    assert linea(medida, etiquetas, campos) == esperado
    p = analizar(esperado)                     # y vuelta atrás
    assert p.medida == medida and p.etiquetas == {
        k: str(v) for k, v in etiquetas.items()}
    assert p.campos == campos


def test_etiquetas_ordenadas_y_marca():
    ln = linea("m", {"z": "1", "a": "2"}, {"v": 1.5}, 1764766800)
    assert ln == "m,a=2,z=1 v=1.5 1764766800"


@pytest.mark.parametrize("malo", [
    lambda: linea("m", {"a": ""}, {"v": 1.0}),       # etiqueta vacía
    lambda: linea("m", {}, {}),                       # sin campos
    lambda: linea("_m", {}, {"v": 1.0}),              # nombre con _
    lambda: linea("m", {}, {"v": float("nan")}),
    lambda: linea("m", {}, {"t": "dos\nlíneas"}),
    lambda: linea("m", {}, {"v": Entero(-1)}),
    lambda: linea("m", {}, {"v": [1, 2]}),
])
def test_lo_que_influx_no_acepta(malo):
    with pytest.raises((ValueError, TypeError)):
        malo()


@pytest.mark.parametrize("texto", [
    "m", "m v=", "m v=1 marca", 'm t="sin cerrar', "m,a v=1",
    "m v=abc",
])
def test_lineas_mal_formadas(texto):
    with pytest.raises(ValueError):
        analizar(texto)


def test_lote_con_comentarios_y_booleanos():
    pts = analizar_lote("# cabecera\nm a=T,b=FALSE 1\n\nm c=1u 2\n")
    assert [p.campos for p in pts] == [{"a": True, "b": False},
                                       {"c": 1}]


# --- 2. Escritura por lotes contra el servidor simulado -----------------
def lineas(n, t0=1764766800):
    return [linea("ambiente", {"placa": f"p{i % 3}"},
                  {"temp": 20 + i % 7 / 10, "n": i}, t0 + 10 * i)
            for i in range(n)]


def test_lotes_gzip_y_precision():
    with ServidorSimulado(token="t") as s:
        e = Escritor(s.url, "casa", "libro", "t", lote=100)
        assert e.escribir(lineas(250)) == 250
        assert len(s.peticiones) == 3              # 100 + 100 + 50
        assert s.peticiones[0]["cabeceras"]["Content-Encoding"] == \
            "gzip"
        assert s.peticiones[0]["query"]["precision"] == "s"
        p = s.puntos["libro"][1]
        assert p.marca == (1764766800 + 10) * 10**9  # s → ns


def test_reintenta_con_retry_after():
    esperas = []
    with ServidorSimulado(token="t") as s:
        s.fallos += [503, 429]
        e = Escritor(s.url, "casa", "libro", "t", dormir=esperas.append)
        e.escribir(lineas(5))
        assert esperas == [1.0, 1.0] and len(s.puntos["libro"]) == 5


@pytest.mark.parametrize("token, bucket, cuerpo, codigo", [
    ("malo", "libro", lineas(1), 401),
    ("t", "otro", lineas(1), 404),
    ("t", "libro", ["ambiente temp=21.5,", *lineas(2)], 400),
])
def test_errores_que_no_se_reintentan(token, bucket, cuerpo, codigo):
    with ServidorSimulado(token="t") as s:
        e = Escritor(s.url, "casa", bucket, token, dormir=pytest.fail)
        with pytest.raises(ErrorInflux) as exc:
            e.escribir(cuerpo)
        assert exc.value.codigo == codigo
        assert s.puntos["libro"] == []             # nada a medias


def test_gzip_ahorra(tmp_path):
    crudo = ("\n".join(lineas(500)) + "\n").encode()
    assert len(gzip.compress(crudo)) < len(crudo) / 4


# --- 3. Cliente oficial y lectura ------------------------------------
def test_cliente_oficial_escribe_y_lee():
    pytest.importorskip("influxdb_client")
    with ServidorSimulado(token="t") as s:
        escribir_con_cliente_oficial(s.url, "casa", "libro", "t",
                                     lineas(30))
        df = leer_con_cliente_oficial(s.url, "casa", "t",
                                      flux("libro", "ambiente", 24))
    assert len(df) == 30 and {"placa", "temp", "n"} <= set(df.columns)
    assert df.index.tz is not None


def test_leer_por_http_csv_plano():
    with ServidorSimulado(token="t") as s:
        Escritor(s.url, "casa", "libro", "t").escribir(lineas(12))
        df = leer_http(s.url, "casa", "t", flux("libro", "ambiente", 1))
        assert s.peticiones[-1]["ruta"] == "/api/v2/query"
    assert list(df.placa[:3]) == ["p0", "p1", "p2"]
    assert df.n.dtype.kind == "i" and len(df) == 12


# --- 4. Análisis con pandas -----------------------------------------
def serie_sintetica():
    rng = np.random.default_rng(61)
    t = pd.date_range("2026-12-01", periods=3 * 360, freq="10s",
                      tz="UTC")
    filas = []
    for placa, sesgo in (("salon", 0.0), ("cocina", 0.4)):
        base = 21 + 1.5 * np.sin(np.arange(len(t)) / 200)
        v = base + sesgo + rng.normal(0, 0.05, len(t))
        if placa == "salon":
            v[500] += 4.0                         # un pico falso
        d = pd.DataFrame({"placa": placa, "temp": v}, index=t)
        if placa == "cocina":
            d = d.drop(d.index[700:760])           # 10 min sin red
        filas.append(d)
    return pd.concat(filas).sort_index()


def test_medias_por_hora():
    m = analisis.medias(serie_sintetica(), "temp", "1h")
    assert m.loc["salon"]["n"].tolist() == [360, 360, 360]
    assert m.loc["cocina"]["n"].sum() == 1080 - 60


def test_anomalia_encuentra_el_pico_y_nada_mas():
    df = serie_sintetica()
    s = df[df.placa == "salon"].temp
    a = analisis.anomalias(s)
    assert a.sum() == 1 and a.iloc[500]


def test_comparar_dos_placas():
    r = analisis.comparar(serie_sintetica(), "temp", "cocina", "salon")
    assert abs(r["dif_media"] - 0.4) < 0.05
    assert r["correlacion"] > 0.95


def test_huecos():
    h = analisis.huecos(serie_sintetica(), periodo_s=10)
    assert list(h.placa) == ["cocina"]
    assert h.segundos.iloc[0] == 610


def test_exportar_csv(tmp_path):
    df = serie_sintetica()
    df.to_csv(tmp_path / "x.csv")
    otra = pd.read_csv(tmp_path / "x.csv", index_col=0,
                       parse_dates=True)
    assert len(otra) == len(df)


# --- 5. Dimensionado: casos límite ------------------------------------
def test_dimensionado():
    assert dimensionado.puntos_dia(1, 10, 1) == 8640
    assert dimensionado.puntos_dia(10, 10, 4) == 345600
    a = dimensionado.trafico_dia(10, 10, 80, lote=1)
    b = dimensionado.trafico_dia(10, 10, 80, lote=6)
    assert a > b > dimensionado.trafico_dia(10, 10, 80, lote=10**9)
    assert dimensionado.disco(0, 10, 4, 2, 365) == 0


# --- 6. El codificador C++ del 61a da lo mismo que Python -------------
@pytest.mark.skipif(not shutil.which("g++"), reason="sin g++")
def test_lineas_h_igual_que_python(tmp_path):
    exe = tmp_path / "arnes_lineas"
    subprocess.run(["g++", "-std=c++17", "-Wall", "-Werror", "-I",
                    str(SRC61 / "include"),
                    str(AQUI / "arnes_lineas.cpp"), "-o", str(exe)],
                   check=True)
    salida = subprocess.run([str(exe)], capture_output=True,
                            text=True, check=True).stdout.splitlines()
    esperado = [
        linea("ambiente", {"placa": "a1b2c3", "sala": "sala de estar"},
              {"temp": 21.53, "hum": 48.2, "rssi": -61}, 1764766800),
        linea(r"m,x", {"k=1": "v,2"}, {"nota": 'di "a" \\ b',
                                        "ok": True}, 5),
        "DESBORDA",
    ]
    assert salida == esperado


def test_leer_varias_tablas_con_columnas_distintas():
    """Flux da una tabla por conjunto de etiquetas; Telegraf, por
    ejemplo, añade «topic» si no se le quita. Se vio contra un
    InfluxDB real: pandas fallaba al leer el CSV de un tirón."""
    with ServidorSimulado(token="t") as s:
        Escritor(s.url, "casa", "libro", "t").escribir(
            lineas(4) + [linea("ambiente", {"placa": "p9", "topic": "x"},
                               {"temp": 30.0}, 1764766900)])
        df = leer_http(s.url, "casa", "t", flux("libro", "ambiente", 1))
        dfo = leer_con_cliente_oficial(s.url, "casa", "t",
                                       flux("libro", "ambiente", 1))
    assert len(df) == len(dfo) == 5
    assert df.topic.isna().sum() == 4


def test_solucion_61_9_deriva():
    sys.path.insert(0, str(AQUI.parents[1] / "soluciones" /
                           "61-e9-deriva"))
    from deriva import deriva
    rng = np.random.default_rng(9)
    t = pd.date_range("2026-11-01", periods=14 * 144, freq="10min",
                      tz="UTC")
    dias = np.arange(len(t)) / 144
    base = 21 + np.sin(dias * 2 * np.pi)
    df = pd.concat([
        pd.DataFrame({"placa": "a", "temp": base + 0.1 * dias +
                      rng.normal(0, 0.05, len(t))}, index=t),
        pd.DataFrame({"placa": "b", "temp": base +
                      rng.normal(0, 0.05, len(t))}, index=t)])
    r = deriva(df, "temp", "a", "b")
    assert abs(r["pendiente_dia"] - 0.1) < 0.005 and r["significativa"]
    quietas = pd.concat([
        pd.DataFrame({"placa": p, "temp": base +
                      rng.normal(0, 0.05, len(t))}, index=t)
        for p in ("a", "b")])
    sin = deriva(quietas, "temp", "a", "b")
    assert abs(sin["pendiente_dia"]) < 0.005
    assert not sin["significativa"]
