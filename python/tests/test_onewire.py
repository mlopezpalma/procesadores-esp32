"""Pruebas del decodificador 1-Wire, del CRC-8 y de la búsqueda de
ROM (capítulo 13). Se ejecutan con:  python -m pytest -q tests
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from decodificadores import errores  # noqa: E402
from decodificadores.onewire import (  # noqa: E402
    DecodificadorOneWire, buscar_roms, crc8, hacer_rom,
    operaciones_busqueda, rom_valida, senal_onewire,
    temperatura_ds18b20)

ROM1 = hacer_rom(0x28, 0x0000_0A1B_2C3D)
ROM2 = hacer_rom(0x28, 0x0000_0A1B_2C3E)
ROM3 = hacer_rom(0x28, 0x7F00_1234_0001)


def scratch(temp_16: int) -> bytes:
    """Scratchpad de un DS18B20 con su CRC (config. 12 bits)."""
    sp = temp_16.to_bytes(2, "little", signed=True) \
        + bytes([0x4B, 0x46, 0x7F, 0xFF, 0x0C, 0x10])
    return sp + bytes([crc8(sp)])


def decodifica(ops, **kw):
    return DecodificadorOneWire().decodificar(senal_onewire(ops, **kw))


# ------------------------------------------------------------ CRC-8

def test_crc8_valor_de_comprobacion():
    # CRC-8/MAXIM de la cadena «123456789» (catálogo de CRC)
    assert crc8(b"123456789") == 0xA1


def test_crc8_de_datos_mas_su_crc_es_cero():
    rng = random.Random(4)
    for _ in range(50):
        d = bytes(rng.randrange(256) for _ in range(7))
        assert crc8(d + bytes([crc8(d)])) == 0


def test_crc8_detecta_un_bit_cambiado():
    assert rom_valida(ROM1)
    for k in range(64):
        mala = bytearray(ROM1)
        mala[k // 8] ^= 1 << (k % 8)
        assert not rom_valida(bytes(mala))


def test_temperaturas_de_la_hoja_de_datos():
    assert temperatura_ds18b20(bytes([0x50, 0x05])) == 85.0
    assert temperatura_ds18b20(bytes([0x91, 0x01])) == 25.0625
    assert temperatura_ds18b20(bytes([0x5E, 0xFF])) == -10.125
    assert temperatura_ds18b20(bytes([0x90, 0xFC])) == -55.0


# ----------------------------------------------- ida y vuelta

def test_leer_rom_ida_y_vuelta():
    ev = decodifica([("reset",), ("w", b"\x33"), ("r", ROM1)])
    assert not errores(ev)
    tipos = [e.tipo for e in ev]
    assert tipos[:3] == ["reset", "presencia", "rom-orden"]
    rom = [e for e in ev if e.tipo == "rom"][0]
    assert rom.extra["rom"] == ROM1 and rom.valor == 0x28


def test_temperatura_completa_con_skip_rom():
    sp = scratch(0x0191)                     # 25,0625 °C
    ops = [("reset",), ("w", b"\xCC\x44"), ("fuerte", 2e-3),
           ("reset",), ("w", b"\xCC\xBE"), ("r", sp)]
    ev = decodifica(ops)
    assert not errores(ev)
    funcs = [e.extra["nombre"] for e in ev if e.tipo == "funcion"]
    assert funcs == ["convertir T", "leer scratchpad"]
    s = [e for e in ev if e.tipo == "scratchpad"][0]
    assert s.extra["celsius"] == 25.0625


def test_elegir_rom_y_jitter():
    ops = [("reset",), ("w", b"\x55" + ROM2 + b"\xBE"),
           ("r", scratch(-162))]
    ev = decodifica(ops, jitter=1e-6, semilla=2)
    assert not errores(ev)
    s = [e for e in ev if e.tipo == "scratchpad"][0]
    assert s.extra["celsius"] == -10.125


# ------------------------------------------------------- fallos

def test_sin_presencia_se_detecta():
    ev = decodifica([("reset",), ("w", b"\x33")], presencia=False)
    err = errores(ev)
    assert len(err) == 1 and "nadie responde" in err[0].error


def test_crc_de_rom_mal_se_detecta():
    mala = bytearray(ROM1)
    mala[3] ^= 0x10
    ev = decodifica([("reset",), ("w", b"\x33"), ("r", bytes(mala))])
    err = errores(ev)
    assert len(err) == 1 and "CRC de la ROM" in err[0].error


def test_crc_del_scratchpad_mal_se_detecta():
    sp = bytearray(scratch(0x0550))
    sp[0] ^= 0x01                            # un bit de la medida
    ev = decodifica([("reset",), ("w", b"\xCC\xBE"), ("r", bytes(sp))])
    assert any("scratchpad" in (e.error or "") for e in ev)


def test_esclavo_que_suelta_pronto_lee_unos():
    # si el esclavo suelta la línea antes de los 15 µs a los que
    # mira el maestro, cada 0 se lee como 1
    ops = [("reset",), ("w", b"\x33"), ("r", ROM1)]
    ev = decodifica(ops, retencion=12e-6)
    assert any("CRC" in (e.error or "") for e in ev)


def test_linea_a_cero_se_detecta():
    tr = senal_onewire([("reset",)])
    n = len(tr.canales["DQ"])
    tr.canales["DQ"][n // 2:] = [0] * (n - n // 2)
    ev = DecodificadorOneWire().decodificar(tr)
    assert any(e.tipo == "bus-a-0" for e in ev)


# ---------------------------------------------- búsqueda de ROM

def test_busqueda_encuentra_todas_en_orden():
    roms = [ROM3, ROM1, ROM2]
    halladas, pasadas = buscar_roms(roms)
    assert sorted(halladas) == sorted(roms)
    assert len(pasadas) == 3


def test_busqueda_con_muchas_roms_aleatorias():
    rng = random.Random(9)
    roms = list({hacer_rom(0x28, rng.randrange(1 << 48))
                 for _ in range(12)})
    halladas, _ = buscar_roms(roms)
    assert sorted(halladas) == sorted(roms)


def test_busqueda_en_la_traza():
    roms = [ROM1, ROM2, ROM3]
    ev = decodifica(operaciones_busqueda(roms))
    assert not errores(ev)
    vistas = [e.extra["rom"] for e in ev if e.tipo == "rom"]
    assert sorted(vistas) == sorted(roms)


def test_busqueda_sin_dispositivos():
    halladas, _ = buscar_roms([])
    assert halladas == []
    ops = [("reset",), ("w", b"\xF0"), ("rbit", 1), ("rbit", 1)]
    ev = decodifica(ops, presencia=False)
    assert any("nadie contesta" in (e.error or "") for e in ev)
