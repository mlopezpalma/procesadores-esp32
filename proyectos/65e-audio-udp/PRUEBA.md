# PRUEBA — 65e-audio-udp

## Material
- ESP32 o ESP32-S3, un módulo INMP441, una red WiFi y un PC con Python 3 en la misma red.

## Conexiones
Las de 65d.

## Pasos
1. Copia `include/secretos.ejemplo.h` como `include/secretos.h` con tu red, la IP del PC y el puerto 5005.
2. En el PC: `cd repo/python && python -m dsp.receptor_audio --segundos 10` (si tienes `sounddevice`, además lo oirás).
3. Carga el programa en la placa y habla durante 10 s.
4. Abre `grabacion.wav` y `espectrograma.png`.

## Debe verse
- En el PC: `10.0 s a 16000 Hz, N paquetes perdidos` y las dos salidas.
- En la grabación, tu voz; en el espectrograma, las bandas de la voz por debajo de 4 kHz. Paquetes perdidos pendientes de medir en placa.
- Si no llega nada: cortafuegos del PC (UDP 5005) o IP mal escrita.
