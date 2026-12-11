# Prueba en placa — 23i-pulso-max30102

## Material
- Una placa de cualquier variante y un módulo MAX30102 que admita 3,3 V.
- Atención: en algunos módulos baratos las *pull-up* de I2C van a 1,8 V y el escáner del proyecto 11a no los encuentra.

## Conexiones
| Pin del módulo | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| SDA | GPIO21 | GPIO8 | GPIO6 | GPIO12 |
| SCL | GPIO22 | GPIO9 | GPIO7 | GPIO22 |
| VCC (VIN) | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND |
| INT | sin conectar | | | |

## Pasos
1. Pasa antes el escáner 11a: debe aparecer 0x57.
2. Sube el programa y apoya la yema del dedo sobre el sensor sin apretar, quieto.
3. Cuenta tus pulsaciones en la muñeca durante 30 s y compara.

## Debe verse
- Sin dedo, nada. Con el dedo, tras 4 latidos: `Pulso: NN /min  (IR 1xxxxx)`.
- Diferencia con la cuenta manual: (pendiente de medir en placa). Si aprietas o mueves el dedo, la cifra salta: es el ruido de movimiento.
