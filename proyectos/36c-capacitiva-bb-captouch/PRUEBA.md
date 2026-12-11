# Prueba en placa — 36c-capacitiva-bb-captouch

## Material
- Cualquier placa del libro y un módulo táctil capacitivo con FT6236, CST816 o GT911 (o una pantalla que lo lleve), con pull-ups de I2C (los módulos suelen traerlos).

## Conexiones
| Señal del táctil | ESP32 | S2 / S3 | C3 / C6 / H2 |
|---|---|---|---|
| SDA | 21 | 8 | 6 |
| SCL | 22 | 9 | 7 |
| INT | 4 | 4 | 4 |
| RST | 5 | 5 | 5 |
| VCC / GND | 3V3 / GND | 3V3 / GND | 3V3 / GND |

## Pasos
1. Sube el programa y abre el monitor.
2. Toca con un dedo; luego con dos (FT6236: 2 dedos; GT911: hasta 5; CST816: uno).
3. Desliza y mantén pulsado.

## Debe verse
- `Controlador: FT6x36` (o `CST8xx`, `GT911`).
- Gestos con su posición. Con dos dedos, la línea `2 dedos: (…) (…)`.
- Si sale «No responde ningún controlador táctil»: revisa SDA/SCL y, en el CST816, toca la pantalla al arrancar (duerme y no contesta sin dedo).
- **En el C6, comprobar el arranque con el módulo conectado** (pendiente de probar en placa): INT y RST caen en los GPIO 4 y 5, que en el C6 son de *strapping* (MTMS y MTDI). Arranca con el táctil enchufado y pulsa RESET varias veces; si alguna vez no arranca o entra en otro modo, mueve INT y RST a GPIO libres (por ejemplo 2 y 3) y cambia el `#else` de `main.cpp`.
