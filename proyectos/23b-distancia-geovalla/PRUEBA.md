# Prueba en placa — 23b-distancia-geovalla

## Material
- Lo mismo que 23a, una batería USB para salir a la calle y un LED con 330 Ω (salvo en el ESP32, que usa el LED de la placa).

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| TX del GPS → RX del ESP32 | GPIO26 | GPIO18 | GPIO4 | GPIO3 | GPIO2 | GPIO10 |
| RX del GPS ← TX del ESP32 | GPIO27 | GPIO17 | GPIO5 | GPIO10 | GPIO3 | GPIO11 |
| VCC del módulo | 3V3 o 5V (según el módulo) | ídem | ídem | ídem | ídem | ídem |
| GND | GND | GND | GND | GND | GND | GND |
| LED (ánodo, con 330 Ω; cátodo a GND) | GPIO2 (en placa) | GPIO21 | GPIO7 | GPIO0 | GPIO11 | GPIO1 |

## Pasos
1. Cambia `DESTINO_LAT` y `DESTINO_LON` por un punto que conozcas (por ejemplo, de un mapa web) y sube el programa.
2. Espera al fijo con HDOP ≤ 2: ese punto queda como centro de la geovalla.
3. Aléjate andando más de 55 m y vuelve.

## Debe verse
- `Geovalla: centro … radio 50 m`.
- Cada segundo, la distancia al destino calculada con el haversine y la de TinyGPSPlus, con menos de un 0,5 % de diferencia entre ellas, y el rumbo con su punto cardinal.
- `>>> SALIDA de la geovalla` al pasar de 55 m (el LED se enciende) y `>>> ENTRADA` al volver a menos de 50 m (se apaga). En reposo no debe dispararse nunca.
- Distancia al destino frente a la del mapa web: (pendiente de medir en placa).
