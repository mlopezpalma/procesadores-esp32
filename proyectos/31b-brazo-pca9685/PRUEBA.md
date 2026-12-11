# Prueba en placa — 31b-brazo-pca9685

## Material
- El brazo y la fuente de 31a.
- Un módulo PCA9685 de 16 canales (dirección 0x40, puentes A0–A5 sin soldar).
- Opcional: analizador lógico u osciloscopio para medir la frecuencia real.

## Conexiones
| Señal | ESP32 | S2 / S3 | C3 / C6 | H2 |
|---|---|---|---|---|
| SDA / SCL | GPIO21 / 22 | GPIO8 / 9 | GPIO6 / 7 | GPIO12 / 22 |
| VCC (lógica) | 3V3 | 3V3 | 3V3 | 3V3 |
| V+ (servos) | fuente de 5–6 V | igual | igual | igual |
| Servos | canal 0 base, 1 hombro, 2 codo | igual | igual | igual |

## Pasos
1. Sube el programa: debe escribir `# brazo listo` y no `# PCA9685 no responde`.
2. Si tienes analizador, mide el periodo de un canal: debe ser de unos 20 ms. Si sale, por ejemplo, 19,1 ms, corrige `F_OSC` en proporción.
3. Repite los pasos 3 a 6 de 31a.

## Debe verse
- Las mismas respuestas que 31a.
- Frecuencia medida del PWM: (pendiente de medir en placa).
- Movimiento sin escalones visibles.

**Seguridad:** las de 31a; el PCA9685 no limita la corriente de los servos.
