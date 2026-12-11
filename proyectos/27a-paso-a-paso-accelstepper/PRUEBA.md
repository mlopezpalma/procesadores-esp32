# Prueba en placa — 27a-paso-a-paso-accelstepper

> **Seguridad.** Ajusta Vref con el motor parado y destornillador de plástico. No desconectes el motor con el módulo alimentado. Condensador de ≥ 100 µF junto a VMOT. El módulo y el motor se calientan: no los toques en marcha.

## Material
- Placa ESP32, S2, S3, C3, C6 o H2.
- Módulo A4988 o DRV8825, motor NEMA 17 bipolar, fuente de 12–24 V (≥ 2 A), condensador de 100 µF/35 V.
- Polímetro para medir Vref.

## Conexiones
| Módulo | ESP32 | S2 / S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|
| STEP | GPIO25 | GPIO4 | GPIO4 | GPIO18 | GPIO10 |
| DIR | GPIO26 | GPIO5 | GPIO5 | GPIO19 | GPIO11 |
| EN | GPIO27 | GPIO6 | GPIO10 | GPIO20 | GPIO12 |
| VDD / GND | 3,3 V / GND | igual | igual | igual | igual |
| VMOT / GND | fuente (+) / fuente (−), unida a GND de la placa | igual | igual | igual | igual |
| MS1, MS2, MS3 | 3,3 V (1/16) | igual | igual | igual | igual |
| RESET + SLEEP | unidos entre sí | igual | igual | igual | igual |

## Pasos
1. Sin motor ni ESP32, alimenta el módulo y ajusta Vref (A4988 R068: ≈ 0,65 V; DRV8825 R100: ≈ 0,60 V para 1,2 A).
2. Corta la alimentación, conecta el motor y la placa, y vuelve a alimentar.
3. Sube el programa y abre el monitor serie a 115200.
4. Escribe `m 3200`, después `v 6400` y `m -6400`, y por último `v 20000` y `m 32000`.

## Debe verse
- `27a: 3200 micropasos/vuelta` y una vuelta con rampa al arrancar.
- Cada 0,5 s, `pos=… v=… pasos/s hueco=… us`; la velocidad sube, se mantiene y baja.
- Con `v 20000`, anota la velocidad real máxima y el hueco: (pendiente de medir en placa).
