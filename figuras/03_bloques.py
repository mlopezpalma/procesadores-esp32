"""Figura 3.1 — Diagrama de bloques del ESP32 y del ESP32-C6, dibujado
con los datos de investigacion/variantes.json (nada se teclea a mano).
"""
import json
from pathlib import Path

from cajas_cap01_03 import GRIS, caja, guardar, lienzo

RAIZ = Path(__file__).resolve().parents[2]
DATOS = {d["variante"]: d for d in json.loads(
    (RAIZ / "investigacion" / "variantes.json").read_text("utf-8"))}


def v(chip, campo):
    """Valor del campo como texto corto."""
    x = DATOS[chip][campo]["valor"]
    if isinstance(x, bool):
        return "sí" if x else "no"
    if isinstance(x, dict):
        return str(x.get("canales", x))
    return str(x)


def bloque(ax, x0, chip):
    w = 2.25
    caja(ax, x0, 0.05, w, 3.55, "")
    ax.text(x0 + w / 2, 3.45, chip, ha="center", fontweight="bold")
    cpu = (f"CPU {v(chip, 'arquitectura_cpu').split(' (')[0]}\n"
           f"{v(chip, 'nucleos')} núcleo(s) · "
           f"{v(chip, 'frecuencia_max')} MHz")
    caja(ax, x0 + 0.08, 2.7, w - 0.16, 0.55, cpu, relleno=GRIS, tam=7)
    caja(ax, x0 + 0.08, 2.15, w - 0.16, 0.45,
         "Bajo consumo:\n" + v(chip, "coprocesador_bajo_consumo"), tam=7)
    mem = (f"SRAM {v(chip, 'sram_interna')} KB · "
           f"ROM {v(chip, 'rom')} KB\nSRAM RTC/LP "
           f"{v(chip, 'sram_rtc')} KB · caché → flash")
    caja(ax, x0 + 0.08, 1.6, w - 0.16, 0.45, mem, tam=7)
    radio = "WiFi: " + v(chip, "wifi").split(",")[0].split(" (")[0]
    radio += "\nBT clásico: " + v(chip, "bluetooth_classic")
    radio += " · BLE " + v(chip, "ble_version")
    radio += "\n802.15.4: " + ("sí" if DATOS[chip]["ieee802154"]["valor"]
                              else "no")
    caja(ax, x0 + 0.08, 0.95, w - 0.16, 0.55, radio, tam=7)
    per = (f"UART {v(chip, 'uart')} · SPI {v(chip, 'spi')} · "
           f"I2C {v(chip, 'i2c')}\nI2S {v(chip, 'i2s')} · "
           f"TWAI {v(chip, 'twai')} · RMT {v(chip, 'rmt')} · "
           f"LEDC {v(chip, 'ledc')}\nGPIO {v(chip, 'gpio')} · "
           f"ADC {v(chip, 'adc')} canales\nUSB: "
           f"{v(chip, 'usb').split(' (')[0]}")
    caja(ax, x0 + 0.08, 0.12, w - 0.16, 0.76, per, relleno=GRIS, tam=7)


fig, ax = lienzo(4.7, 3.65)
bloque(ax, 0.05, "ESP32")
bloque(ax, 2.4, "ESP32-C6")
guardar(fig, "03-bloques-esp32-c6.png")
