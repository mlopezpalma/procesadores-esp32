# PRUEBA — 54a-maestro-medidor

## Material
- Una placa ESP32 (o S2, S3, C3, C6, H2), un módulo transceptor MAX3485 de 3,3 V.
- Un medidor Eastron SDM120-Modbus (2400 8N1, dirección 1 de fábrica) o un PZEM-004T v3.0 (TTL, 9600 8N1; pon `USAR_SDM120 0`).
- Resistencias de 120 Ω y dos de 390 Ω; cable de par trenzado.
- **El medidor se conecta a la red de 230 V: lo instala quien esté habilitado para ello.** El ESP32 solo toca los bornes de comunicación.

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| RO (RX) | 26 | 18 | 4 | 4 | 6 | 10 |
| DI (TX) | 27 | 17 | 5 | 5 | 7 | 11 |
| DE y /RE | 25 | 16 | 6 | 6 | 3 | 12 |

A y B del MAX3485 a A y B del medidor; 120 Ω entre A y B en cada extremo; 390 Ω de A a 3V3 y de B a GND, solo en el maestro.

## Pasos
1. `pio run -e esp32 -t upload` y `pio device monitor`.
2. Con una carga conocida (una bombilla, un calefactor), compara la potencia con su placa de características.
3. Cambia A por B y observa.

## Debe verse
- Cada 2 s: `230,… V  … A  … W  50,0… Hz  … kWh` y `(… ms; buenas N, malas 0)`.
- Con A y B cambiados: `registro 0x0000: error 0xE2` (sin respuesta) y, tras 2 s de plazo por lectura, `malas` aumenta.
