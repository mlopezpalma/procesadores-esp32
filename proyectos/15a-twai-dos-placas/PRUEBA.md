# PRUEBA — 15a-twai-dos-placas

## Material
- Dos placas ESP32 (pueden ser de variantes distintas) y dos módulos SN65HVD230.
- Par trenzado de 20 cm a 2 m y dos resistencias de 120 Ω si los módulos no las traen.

## Conexiones
| Pin del módulo SN65HVD230 | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| 3V3 | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND | GND | GND |
| CTX | 21 | 9 | 4 | 4 | 2 | 0 |
| CRX | 22 | 10 | 5 | 5 | 3 | 1 |
| CANH, CANL | a los de la otra placa | | | | | |

Masa común entre las placas. Con todo apagado, entre CANH y CANL deben medirse unos 60 Ω.

## Pasos
1. Carga el proyecto en las dos placas (`pio run -e <entorno> -t upload`).
2. Abre un monitor serie para cada una.
3. Desconecta la alimentación del transceptor de una placa y vuelve a conectarla.

## Debe verse
- `Nodo 0x..: TX=GPIO.. RX=GPIO.., 500000 bit/s` en cada placa.
- En cada monitor, dos líneas por segundo `RX id=0x1.. dlc=4 contador=N` con el número de nodo de la otra placa y N creciente.
- Con la otra placa desconectada: no llega nada y, cuando se llena la cola, `transmit: ESP_ERR_TIMEOUT`. Al reconectar, las tramas pendientes llegan seguidas.
