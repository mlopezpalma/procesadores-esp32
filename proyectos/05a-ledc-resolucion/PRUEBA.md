# Prueba en placa — 05a-ledc-resolucion

## Material
- Placa ESP32, S2, S3, C3, C6 o H2.
- LED y resistencia de 330 Ω.

## Conexiones
| Señal | ESP32 | S2 / S3 / C3 | C6 | H2 |
|---|---|---|---|---|
| PIN_LED → 330 Ω → ánodo del LED | GPIO18 | GPIO4 | GPIO18 | GPIO10 |
| Cátodo del LED | GND | GND | GND | GND |

## Pasos
1. Sube el programa y abre el monitor serie.
2. Copia la tabla «frecuencia → bits máximos» y compárala con la tabla calculada del capítulo 5.
3. Mira el LED: debe subir y bajar de brillo de forma suave en unos 2 s.

## Debe verse
- `Límite del chip: 20 bits` (ESP32, C6, H2) o `14 bits` (S2, S3, C3).
- Ocho líneas `frecuencia -> bits`. La predicción está en el capítulo; lo medido: pendiente de medir en placa.
- El LED respira sin escalones visibles en la zona oscura.
