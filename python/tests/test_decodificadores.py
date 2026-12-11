"""Pruebas de los decodificadores de buses (capítulos 10-12).

Tres familias de pruebas:
  1. ida y vuelta: bytes -> traza -> decodificador -> mismos bytes;
  2. fallos inyectados que el decodificador tiene que señalar;
  3. el límite del error de baudios que admite la UART.

Se ejecutan con:  python -m pytest -q tests
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from decodificadores import (  # noqa: E402
    DecodificadorI2C, DecodificadorSPI, DecodificadorUART,
    TransaccionI2C, anadir_pulso, errores, guardar_csv, leer_csv,
    miso_de, senal_i2c, senal_spi, senal_uart, valores)
from decodificadores.__main__ import main as cli  # noqa: E402

BAUD = 115200
TODOS = bytes(range(256))


def uart_ok(datos, error=0.0, os=16, **kw) -> bool:
    """True si la UART recibe exactamente lo enviado y sin errores."""
    tr = senal_uart(datos, BAUD, os * BAUD, error_baudios=error,
                    **kw)
    formato = {k: v for k, v in kw.items()
               if k in ("paridad", "bits", "parada")}
    ev = DecodificadorUART(BAUD, **formato).decodificar(tr)
    return valores(ev) == datos and not errores(ev)


# ---------------------------------------- UART: ida y vuelta

@pytest.mark.parametrize("paridad", [None, "par", "impar"])
@pytest.mark.parametrize("parada", [1, 2])
def test_uart_ida_y_vuelta(paridad, parada):
    assert uart_ok(TODOS, paridad=paridad, parada=parada)


def test_uart_siete_bits():
    datos = bytes(range(128))
    assert uart_ok(datos, bits=7, paridad="par")


def test_uart_con_jitter_pequeno():
    # 2 % de bit de ruido en cada flanco no debe molestar
    assert uart_ok(TODOS, jitter=0.02 / BAUD, semilla=3)


def test_uart_tramas_seguidas_sin_reposo():
    # sin un solo bit de reposo entre tramas (FIFO llena)
    assert uart_ok(TODOS, separacion=0.0)


def test_uart_invertida():
    tr = senal_uart(b"RS-232", BAUD, 16 * BAUD, invertida=True)
    ev = DecodificadorUART(BAUD, invertida=True).decodificar(tr)
    assert valores(ev) == b"RS-232"


# ---------------------------------------- UART: fallos

def test_uart_paridad_mala_se_detecta():
    tr = senal_uart(b"ABCDEF", BAUD, 16 * BAUD, paridad="par",
                    paridad_mala={2, 4})
    ev = DecodificadorUART(BAUD, paridad="par").decodificar(tr)
    malos = [k for k, e in enumerate(ev) if e.error]
    assert malos == [2, 4]
    assert all(e.error == "paridad mala" for e in errores(ev))


def test_uart_error_de_trama_se_detecta():
    tr = senal_uart(b"\x55\x55\x55", BAUD, 16 * BAUD,
                    parada_mala={1})
    ev = DecodificadorUART(BAUD).decodificar(tr)
    assert [e.error for e in errores(ev)] == [
        "error de trama (parada a 0)"]


def test_uart_glitch_no_es_un_byte():
    tr = senal_uart(b"OK", BAUD, 16 * BAUD, reposo=6)
    anadir_pulso(tr, "TX", 1.0 / BAUD, 0.2 / BAUD, 0)
    ev = DecodificadorUART(BAUD).decodificar(tr)
    assert ev[0].tipo == "glitch" and ev[0].error
    assert valores(ev) == b"OK"


def test_uart_ruptura():
    tr = senal_uart(b"\x00", BAUD, 16 * BAUD, parada_mala={0})
    ev = DecodificadorUART(BAUD).decodificar(tr)
    assert ev[0].tipo == "ruptura"


def test_uart_baudios_equivocados():
    # el receptor espera 9600 y llega 115200: basura o errores
    tr = senal_uart(b"Hola", BAUD, 16 * BAUD)
    ev = DecodificadorUART(9600).decodificar(tr)
    assert valores(ev) != b"Hola"


# ---------------------------------------- UART: límite de baudios

def limite_teorico(oversampling: int = 16, bits_hasta_parada=9.5):
    """(0,5 - 1/OS) / 9,5: el centro de la parada (bit 9,5 de una
    trama 8N1) no puede desplazarse más de medio bit, menos la
    incertidumbre de 1/OS bit al detectar el flanco de inicio."""
    return (0.5 - 1.0 / oversampling) / bits_hasta_parada


def test_uart_dentro_del_limite_funciona():
    lim = limite_teorico()
    for signo in (+1, -1):
        e = signo * 0.95 * lim
        assert uart_ok(TODOS, error=e), f"falla con {e:+.2%}"


def test_uart_fuera_del_limite_falla():
    # medio bit entero de desplazamiento: 0,5/9,5 = 5,3 %
    for e in (+0.065, -0.065):
        assert not uart_ok(TODOS, error=e), f"no falla con {e:+.2%}"


def test_uart_limite_empirico_cerca_del_teorico():
    """Barrido del error: el primer fallo aparece cerca del límite
    con incertidumbre (4,6 %) y antes del límite sin ella (5,3 %).
    El margen del 10 % cubre el redondeo a muestras enteras."""
    for signo in (+1, -1):
        pasos = [signo * k / 1000 for k in range(30, 80)]
        primero = next(e for e in pasos
                       if not uart_ok(TODOS, error=e))
        lim_sup = 0.5 / 9.5 + 0.002     # + dos pasos del barrido
        assert 0.9 * limite_teorico() <= abs(primero) <= lim_sup


# ---------------------------------------- I2C

def i2c_ok(trs, frec=100e3, fs=4e6, **kw):
    ev = DecodificadorI2C().decodificar(senal_i2c(trs, frec, fs, **kw))
    return ev


def test_i2c_ida_y_vuelta_escritura_y_lectura():
    rng = random.Random(1)
    trs = []
    for _ in range(20):
        d = rng.randrange(0x08, 0x78)
        w = bytes(rng.randrange(256)
                  for _ in range(rng.randrange(1, 5)))
        r = bytes(rng.randrange(256)
                  for _ in range(rng.randrange(0, 4)))
        trs.append(TransaccionI2C(d, w, r))
    ev = i2c_ok(trs)
    assert not errores(ev)
    dirs = [e.valor for e in ev if e.tipo == "direccion"]
    esperadas = []
    for t in trs:
        esperadas += [t.direccion] * (2 if t.leer else 1)
    assert dirs == esperadas
    datos = valores(ev)
    assert datos == b"".join(t.escribir + t.leer for t in trs)


def test_i2c_who_am_i_con_start_repetido():
    ev = i2c_ok([TransaccionI2C(0x68, b"\x75", b"\x68")], 400e3)
    tipos = [e.tipo for e in ev]
    assert tipos == ["start", "direccion", "dato", "start-repetido",
                     "direccion", "dato", "stop"]
    assert ev[4].extra["rw"] == "L" and ev[5].valor == 0x68
    assert ev[5].extra["ack"] is False      # NACK del maestro: fin


def test_i2c_direccion_de_10_bits():
    ev = i2c_ok([TransaccionI2C(0x2A5, b"\x11", diez_bits=True)])
    d = [e for e in ev if e.tipo == "direccion"]
    assert d[0].valor == 0x2A5 and not errores(ev)


def test_i2c_sin_ack_se_detecta():
    ev = i2c_ok([TransaccionI2C(0x3C, b"\x00", responde=False)])
    err = errores(ev)
    assert len(err) == 1 and "nadie responde en 0x3C" in err[0].error


def test_i2c_byte_rechazado_se_detecta():
    ev = i2c_ok([TransaccionI2C(0x50, b"\x01\x02\x03", nack_en=1)])
    err = errores(ev)
    assert len(err) == 1 and err[0].valor == 0x02


def test_i2c_estiramiento_se_anota_y_no_es_error():
    ev = i2c_ok([TransaccionI2C(0x40, b"\xAA")], estiramiento=50e-6)
    est = [e for e in ev if e.tipo == "estiramiento"]
    assert len(est) == 2 and not errores(ev)
    assert est[0].extra["us"] == pytest.approx(55, abs=1)


def test_i2c_jitter_moderado():
    trs = [TransaccionI2C(0x48, bytes(range(16)))]
    ev = i2c_ok(trs, 400e3, 16e6, jitter=0.03 / 400e3, semilla=7)
    assert valores(ev) == bytes(range(16)) and not errores(ev)


def test_i2c_subida_lenta_rompe_el_bus():
    """Una pull-up con demasiada capacidad retrasa cada subida.
    Si el retraso supera el medio periodo alto de SCL, desaparecen
    los pulsos de reloj y los bytes llegan mal."""
    trs = [TransaccionI2C(0x48, bytes(range(8)))]
    T = 1 / 400e3
    bueno = i2c_ok(trs, 400e3, 16e6, subida=0.2 * T)
    assert valores(bueno) == bytes(range(8)) and not errores(bueno)
    malo = i2c_ok(trs, 400e3, 16e6, subida=0.6 * T)
    assert valores(malo) != bytes(range(8)) or errores(malo)


def test_i2c_sin_stop_al_final():
    tr = senal_i2c([TransaccionI2C(0x20, b"\x01")], 100e3, 4e6)
    n = int(tr.n * 0.8)       # se corta la captura antes del STOP
    for c in tr.canales:
        tr.canales[c] = tr.canales[c][:n]
    ev = DecodificadorI2C().decodificar(tr)
    assert any(e.error == "transacción sin STOP" for e in ev)


# ---------------------------------------- SPI

@pytest.mark.parametrize("modo", [0, 1, 2, 3])
def test_spi_ida_y_vuelta_cuatro_modos(modo):
    rng = random.Random(modo)
    mosi = bytes(rng.randrange(256) for _ in range(32))
    miso = bytes(rng.randrange(256) for _ in range(32))
    tr = senal_spi(mosi, miso, 1e6, 8e6, modo=modo)
    ev = DecodificadorSPI(modo).decodificar(tr)
    assert not errores(ev)
    assert valores(ev, "palabra") == mosi and miso_de(ev) == miso


def test_spi_lsb_primero_y_jitter():
    mosi = bytes(range(0, 256, 7))
    tr = senal_spi(mosi, None, 2e6, 32e6, modo=0, msb_primero=False,
                   jitter=0.02 / 2e6, semilla=5)
    ev = DecodificadorSPI(0, msb_primero=False).decodificar(tr)
    assert valores(ev, "palabra") == mosi


def test_spi_palabras_de_16_bits():
    tr = senal_spi(bytes([0xAB]), bytes([0]), 1e6, 8e6, bits=8)
    ev = DecodificadorSPI(0, bits=16).decodificar(tr)
    assert any("CS subió tras 8 de 16 bits" in (e.error or "")
               for e in ev)


def test_spi_cs_sube_antes_de_tiempo():
    tr = senal_spi(b"\x9F\x00\x00", None, 1e6, 8e6,
                   cs_sube_tras_bits=13)
    ev = DecodificadorSPI(0).decodificar(tr)
    err = errores(ev)
    assert len(err) == 1 and "tras 5 de 8 bits" in err[0].error
    assert valores(ev, "palabra") == b"\x9F"


def test_spi_modo_equivocado_se_detecta():
    tr = senal_spi(b"\x9F", None, 1e6, 8e6, modo=0)
    ev = DecodificadorSPI(3).decodificar(tr)     # CPOL distinto
    assert any("CPOL" in (e.error or "") for e in ev)


def test_spi_cpha_equivocado_desplaza_los_bits():
    tr = senal_spi(b"\x9F\x81", None, 1e6, 8e6, modo=0)
    ev = DecodificadorSPI(1).decodificar(tr)     # mismo CPOL
    assert valores(ev, "palabra") != b"\x9F\x81"


# ------------------------------------------- CSV y línea de órdenes

def test_csv_ida_y_vuelta(tmp_path):
    tr = senal_uart(b"CSV", BAUD, 16 * BAUD)
    ruta = tmp_path / "captura.csv"
    guardar_csv(tr, str(ruta))
    tr2 = leer_csv(str(ruta))
    assert tr2.fs == tr.fs and tr2.canales == tr.canales


def test_csv_estilo_sigrok_con_renombrado(tmp_path, capsys):
    tr = senal_uart(b"Hi", BAUD, 16 * BAUD)
    ruta = tmp_path / "pv.csv"
    with open(ruta, "w") as f:
        f.write("; CSV generado por un analizador\n")
        f.write("; Samplerate: 1.8432 MHz\nD0\n")
        f.write("\n".join(map(str, tr.canales["TX"])) + "\n")
    codigo = cli(["uart", str(ruta), "--canal", "D0=TX"])
    salida = capsys.readouterr().out
    assert codigo == 0 and "0x48" in salida and "0x69" in salida
