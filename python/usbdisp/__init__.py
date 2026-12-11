"""Programas de PC del capítulo 56 (el ESP32-S2/S3 como dispositivo
USB con TinyUSB).

  msos20       descriptores Microsoft OS 2.0 (WinUSB sin Zadig)
  vendor       cliente pyusb de la clase vendor del proyecto 56f
  caudal_cdc   caudal del puerto CDC de 56c con pyserial
  hid          informes HID de 56a y 56b leídos de /dev/hidrawN
  midi         paquetes USB-MIDI y mensajes MIDI de 56e

Todo lo que interpreta bytes son funciones puras, probadas en
tests/test_usbdisp.py sin placa.
"""
