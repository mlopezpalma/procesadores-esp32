# Prueba en placa — 23j-microfono-inmp441

## Material
- Una placa de cualquier variante y un módulo INMP441.
- Opcional: un sonómetro o una aplicación de sonómetro en el móvil para comparar.

## Conexiones
| Pin del módulo | ESP32 | S2 / S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|
| SCK (reloj de bit) | GPIO32 | GPIO12 | GPIO4 | GPIO21 | GPIO10 |
| WS (selección de palabra) | GPIO25 | GPIO13 | GPIO5 | GPIO22 | GPIO11 |
| SD (datos) | GPIO33 | GPIO14 | GPIO6 | GPIO23 | GPIO12 |
| L/R | GND | GND | GND | GND | GND |
| VDD | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND | GND |

## Pasos
1. Sube el programa y quédate en silencio.
2. Habla a 30 cm y después da una palmada.

## Debe verse
- Unas 15 líneas por segundo (bloques de 64 ms).
- En silencio, un nivel bajo (decenas de dB SPL); hablando, entre 60 y 70 dB SPL; la palmada, mucho más.
- Si la salida es siempre 0 o −240 dBFS: L/R suelto o SD mal conectado.
- Comparación con un sonómetro: (pendiente de medir en placa).
