"""Caudal del puerto CDC de TinyUSB (proyecto 56c) con pyserial.

Busca la placa por VID:PID con buscar_esp32 (capítulo 17), pide a la
placa n bytes y mide cuánto tardan en llegar; luego le envía n
bytes y lee el tiempo que midió ella. Los baudios del puerto no
cambian nada: en CDC los datos van en paquetes bulk de 64 B.

    python -m usbdisp.caudal_cdc --bytes 1000000
    python -m usbdisp.caudal_cdc --puerto /dev/ttyACM1
"""
from __future__ import annotations

import argparse
import sys
import time

import serial


def patron_correcto(datos: bytes, inicio: int = 0) -> bool:
    """56c envía el byte k como k & 0xFF."""
    return all(b == (inicio + i) & 0xFF for i, b in enumerate(datos))


def medir_envio(puerto, n: int, reloj=time.perf_counter) -> dict:
    """La placa envía n bytes; devuelve kB/s y si el patrón llegó."""
    puerto.reset_input_buffer()
    puerto.write(f"ENVIA {n}\n".encode())
    recibido, t0 = bytearray(), None
    while len(recibido) < n:
        trozo = puerto.read(min(65536, n - len(recibido)))
        if not trozo:
            raise TimeoutError(f"llegaron {len(recibido)} de {n} B")
        if t0 is None:
            t0 = reloj()            # desde el primer trozo
        recibido += trozo
    t = reloj() - t0
    return {"bytes": n, "s": t, "kB_s": n / t / 1000 if t else 0.0,
            "ok": patron_correcto(recibido)}


def medir_recepcion(puerto, n: int) -> dict:
    """El PC envía n bytes; la placa contesta «OK n t_us»."""
    puerto.reset_input_buffer()
    puerto.write(f"RECIBE {n}\n".encode())
    puerto.write(bytes(k & 0xFF for k in range(n)))
    linea = puerto.readline().decode().split()
    if len(linea) != 3 or linea[0] != "OK":
        raise RuntimeError(f"respuesta inesperada: {linea}")
    t = int(linea[2]) / 1e6
    return {"bytes": n, "s": t, "kB_s": n / t / 1000 if t else 0.0}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--puerto", help="por omisión, el primero nativo")
    ap.add_argument("--bytes", type=int, default=200_000)
    a = ap.parse_args(argv)
    nombre = a.puerto
    if nombre is None:
        from buscar_esp32 import buscar   # repo/python, capítulo 17
        nativos = [p for p in buscar() if p["nativo"]]
        if not nativos:
            print("No hay ninguna placa con USB nativo",
                  file=sys.stderr)
            return 1
        nombre = nativos[0]["puerto"]
    with serial.Serial(nombre, 115200, timeout=2) as p:
        ida = medir_envio(p, a.bytes)
        vuelta = medir_recepcion(p, a.bytes)
    print(f"placa -> PC: {ida['kB_s']:.0f} kB/s "
          f"(patrón {'bien' if ida['ok'] else 'MAL'})")
    print(f"PC -> placa: {vuelta['kB_s']:.0f} kB/s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
