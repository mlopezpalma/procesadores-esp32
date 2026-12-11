# Prueba en placa — 20d-scd40-co2

SCD40: CO₂.

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2.
- Un módulo SCD40 (o SCD41).
- Una ventana al exterior (para la calibración forzada) y una bolsa de plástico (opcional).

## Conexiones
| Señal | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| SDA | GPIO21 | GPIO8 | GPIO6 | GPIO12 |
| SCL | GPIO22 | GPIO9 | GPIO7 | GPIO22 |
| VDD | 3V3 | 3V3 | 3V3 | 3V3 |
| GND | GND | GND | GND | GND |

## Pasos
1. Sube el programa: imprime el número de serie y el estado de la ASC.
2. Sopla suavemente hacia el sensor: el CO₂ debe subir en las líneas siguientes.
3. Pon el sensor junto a la ventana abierta 5 min y escribe `c420`.
4. Escribe `p` seguida de tu presión en hPa (por ejemplo `p950`).

## Debe verse
- `SCD4x serie …, ASC sí` y una línea cada 5 s: `s,CO2_ppm,T_C,HR_pct`.
- Al aire libre, del orden de 400–450 ppm; en una habitación cerrada con gente, cientos de ppm más.
- Tras `c420`: `# FRC: corrección N ppm` (N medido: pendiente de medir en placa). Si llevas menos de 3 min: `# FRC: espera a llevar 3 min midiendo`.
