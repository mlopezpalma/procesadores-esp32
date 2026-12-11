"""Cliente pyusb de la interfaz vendor del proyecto 56f (cap. 56).

pyusb 1.3.1 habla con libusb-1.0, que existe en los tres sistemas:
en Linux viene con la distribución (y hace falta la regla udev de
repo/linux/99-esp32-usb-dispositivo.rules), en Windows usa WinUSB
(que 56f instala solo con su descriptor MS OS 2.0) y en macOS se
instala con Homebrew (brew install libusb).

    python -m usbdisp.vendor led 1
    python -m usbdisp.vendor estado
    python -m usbdisp.vendor eco "hola"
    python -m usbdisp.vendor caudal 65536
"""
from __future__ import annotations

import argparse
import struct
import sys
import time

VID, PID = 0x303A, 0x0002      # valores por omisión del núcleo 3.3.13
PET_LED, PET_ESTADO, PET_REINICIA = 0x10, 0x11, 0x12
# bmRequestType: sentido (bit 7) | tipo vendor (0x40) | destinatario
SALIDA = 0x40                  # host -> dispositivo, al dispositivo
ENTRADA = 0xC0                 # dispositivo -> host
CLASE_VENDOR = 0xFF


class Vendor56f:
    """Envoltorio de un usb.core.Device (o de uno falso en pruebas)."""

    def __init__(self, dev, plazo_ms: int = 1000):
        self.dev, self.plazo = dev, plazo_ms
        self.ep_out, self.ep_in = self._endpoints()

    def _endpoints(self):
        """Primer par bulk de la interfaz de clase 0xFF."""
        cfg = self.dev.get_active_configuration()
        for itf in cfg:
            if itf.bInterfaceClass != CLASE_VENDOR:
                continue
            salida = entrada = None
            for ep in itf:
                if ep.bEndpointAddress & 0x80:
                    entrada = ep.bEndpointAddress
                else:
                    salida = ep.bEndpointAddress
            return salida, entrada
        raise RuntimeError("no hay interfaz de clase 0xFF")

    def led(self, encendido: bool) -> None:
        self.dev.ctrl_transfer(SALIDA, PET_LED, int(encendido), 0,
                               None, self.plazo)

    def estado(self) -> dict:
        datos = bytes(self.dev.ctrl_transfer(ENTRADA, PET_ESTADO, 0,
                                             0, 8, self.plazo))
        t_ms, recibidos = struct.unpack("<II", datos)
        return {"t_ms": t_ms, "recibidos": recibidos}

    def reiniciar(self) -> None:
        self.dev.ctrl_transfer(SALIDA, PET_REINICIA, 0, 0, None,
                               self.plazo)

    def eco(self, datos: bytes) -> bytes:
        """Envía por bulk OUT y lee lo mismo por bulk IN."""
        self.dev.write(self.ep_out, datos, self.plazo)
        vuelta = b""
        while len(vuelta) < len(datos):
            vuelta += bytes(self.dev.read(self.ep_in, 64, self.plazo))
        return vuelta

    def caudal(self, n: int, reloj=time.perf_counter) -> float:
        """kB/s de ida y vuelta con bloques de 64 B (un paquete)."""
        bloque = bytes(range(64))
        t0 = reloj()
        for _ in range(n // 64):
            if self.eco(bloque) != bloque:
                raise RuntimeError("el eco no coincide")
        return (n // 64) * 64 / (reloj() - t0) / 1000


def abrir(vid: int = VID, pid: int = PID) -> Vendor56f:
    import usb.core            # pyusb: se importa solo si hay placa
    dev = usb.core.find(idVendor=vid, idProduct=pid)
    if dev is None:
        raise RuntimeError(f"no aparece {vid:04X}:{pid:04X}: ¿cable, "
                           "conector «USB», regla udev?")
    return Vendor56f(dev)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("orden", choices=["led", "estado", "reiniciar",
                                      "eco", "caudal"])
    ap.add_argument("valor", nargs="?", default="")
    a = ap.parse_args(argv)
    v = abrir()
    if a.orden == "led":
        v.led(a.valor == "1")
    elif a.orden == "estado":
        print(v.estado())
    elif a.orden == "reiniciar":
        v.reiniciar()
    elif a.orden == "eco":
        print(v.eco(a.valor.encode()).decode(errors="replace"))
    else:
        print(f"{v.caudal(int(a.valor or 65536)):.1f} kB/s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
