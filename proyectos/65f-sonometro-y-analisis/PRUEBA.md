# PRUEBA — 65f-sonometro-y-analisis

## Material
- ESP32 o ESP32-S3 y un módulo INMP441 (montaje de 65d).
- Un móvil con generador de tonos, con una aplicación de teclado DTMF y, si puedes, un sonómetro de referencia.

## Conexiones
Las de 65d.

## Pasos
1. Carga el programa. Por defecto está en modo `s` (sonómetro).
2. Compara con el sonómetro de referencia a 1 kHz y anota la diferencia.
3. `d`: pulsa teclas DTMF en el móvil cerca del micrófono.
4. `a`: toca o silba un La (440 Hz).
5. `v`: habla y calla.

## Debe verse
- `LAeq,125ms … dB(A)` ocho veces por segundo y `LAeq,1s` una vez; en silencio, por encima de 33 dB(A) (ruido del micrófono).
- `tecla 5`, `tecla #`… una vez por pulsación.
- `440.xx Hz  La  +n cents`.
- `VOZ` al hablar y `---` unos 80 ms después de callar. Valores pendientes de medir en placa.
