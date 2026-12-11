# Prueba en placa — 24c-zumbador-e-i2s

> **Seguridad.** Empieza con la amplitud baja: un altavoz pequeño se rompe con potencia de más. No conectes ninguna salida del MAX98357A a masa (salida en puente).

## Material
- Placa ESP32, S2, S3, C3, C6 o H2.
- Zumbador **pasivo** con transistor NPN y resistencia de base de 1 kΩ (o un zumbador pequeño directo al pin si su hoja de datos lo permite).
- Módulo MAX98357A y altavoz de 8 Ω y ≥ 1 W. Fuente de 5 V que dé al menos 1 A (o el pin de 5 V de la placa si el USB da lo necesario).

## Conexiones
| Señal | ESP32 | S2 / S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|
| PIN_ZUMBADOR | GPIO18 | GPIO4 | GPIO4 | GPIO18 | GPIO10 |
| BCLK del MAX98357A | GPIO26 | GPIO6 | GPIO6 | GPIO21 | GPIO2 |
| LRC del MAX98357A | GPIO25 | GPIO7 | GPIO7 | GPIO22 | GPIO3 |
| DIN del MAX98357A | GPIO22 | GPIO15 | GPIO10 | GPIO23 | GPIO4 |
| VIN y GND del MAX98357A | 5 V y GND común | 5 V y GND común | 5 V y GND común | 5 V y GND común | 5 V y GND común |

## Pasos
1. Sube el programa y abre el monitor serie.
2. Escribe `z`: el zumbador toca la escala de do mayor.
3. Escucha el seno de 440 Hz. Escribe `-` varias veces, luego `+`. Escribe `s` para callarlo.
4. Si tienes osciloscopio, mide la frecuencia de BCLK.

## Debe verse
- `Listo. Órdenes: z, s, +, -` y, con cada orden de amplitud, `seno sí, amplitud 0.177 (-15.0 dBFS)` y similares.
- Ocho notas de 200 ms en el zumbador.
- BCLK de 512 kHz (pendiente de medir en placa). Un tono limpio, sin chasquidos periódicos; si los hay, la tarea de audio no llega a tiempo.
