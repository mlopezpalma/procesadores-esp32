# Prueba en placa — 48a-coordinador-mapa

## Material
- Un C6 o H2 como coordinador y varios nodos del capítulo 47 (al menos un router: 47f, 47g o 48d).

## Conexiones
| Señal | C6 | H2 |
|---|---|---|
| Ninguna: solo USB | — | — |

## Pasos
1. Borra la flash, sube el programa y guarda la salida: `pio device monitor | tee captura.txt`.
2. En menos de 180 s, enciende los nodos (o pulsa BOOT para abrir la red otra vez).
3. Tras varios minutos, en el PC: `python -m zigbee.mapa captura.txt mapa.png` desde `repo/python`.

## Debe verse
- `Coordinador: canal 25, PAN 0x…, red abierta 180 s`.
- Cada minuto, `MAPA canal 25 …` y líneas `ENLACE;0x0000;0x4f3a;router;210;-48`, también las de cada router.
- Un `mapa.png` con el coordinador, los routers y los dispositivos finales, y el LQI de cada enlace.
