# Prueba en placa — 33c-max7219-parola

## Material
- Una placa de cualquier variante.
- Una matriz de 4 módulos MAX7219 de 8 x 8 en cadena (tipo FC-16).
- Una fuente de 5 V que dé al menos 1 A (el USB del PC puede no bastar con brillo alto).

## Conexiones
| Matriz | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| VCC | 5 V | 5 V | 5 V | 5 V | 5 V | 5 V |
| GND | GND | GND | GND | GND | GND | GND |
| DIN | 23 | 35 | 11 | 7 | 7 | 5 |
| CLK | 18 | 36 | 12 | 6 | 6 | 4 |
| CS | 4 | 34 | 10 | 10 | 18 | 1 |

El MAX7219 pide VIH ≥ 3,5 V: con 3,3 V funciona en muchos módulos, pero fuera de la hoja de datos. Para cumplirla, pon un búfer de 5 V con umbral TTL (por ejemplo, de la familia 74HCT) en DIN, CLK y CS.

## Pasos
1. Alimenta la matriz desde la fuente de 5 V y une su GND con el de la placa.
2. Carga el programa y abre el monitor serie.
3. Mide con un polímetro la corriente de la fuente con la intensidad 4 y con la 15.

## Debe verse
- El texto `Feliz Año 2026 - ESP32` entra por la derecha, se para un segundo en el centro y sale por la izquierda, con la ñ con su tilde.
- Tras cada pasada, el monitor imprime `Pasada terminada; intensidad 5 de 15` y el brillo cambia.
- Corriente con texto (no todos los LED encendidos): (pendiente de medir en placa). El capítulo da el peor caso con todos encendidos.
- Si las letras salen giradas o en espejo, tu módulo no es FC-16: prueba `GENERIC_HW` o `PAROLA_HW` en `TIPO`.
