# Prueba en placa — 06b-filtros-adc

## Material
- Placa ESP32, S2, S3, C3, C6 o H2 y un potenciómetro de 10 kΩ.
- Opcional: un cable largo suelto en PIN_ADC para captar ruido de 50 Hz.

## Conexiones
| Señal | ESP32 | S2 / S3 | C3 | C6 / H2 |
|---|---|---|---|---|
| PIN_ADC (cursor del potenciómetro) | GPIO34 | GPIO1 | GPIO3 | GPIO2 |
| Extremos del potenciómetro | 3,3 V y GND | igual | igual | igual |

## Pasos
1. Sube el programa y abre el Serial Plotter (VS Code: extensión Serial Plotter, o el de Arduino IDE) a 115200 baudios.
2. Gira el potenciómetro de golpe y observa las tres curvas.
3. Quita el potenciómetro, deja el cable suelto y toca su punta.

## Debe verse
- Tres trazas: `bruto`, `media` y `exponencial`, 100 puntos por segundo.
- Ante un giro brusco, la media llega al valor final en unos 16 ms y la exponencial lo hace más despacio (≈ 47 ms al 95 %).
- Con el cable suelto, el bruto oscila mucho y las dos curvas filtradas oscilan menos. Amplitudes: pendientes de medir en placa.
