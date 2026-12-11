# Prueba en placa — 47f-enchufe-medida

## Material
- Un C6 o H2, un módulo INA219, un MOSFET de nivel lógico (IRLZ44N), un diodo 1N5819, 100 Ω y 100 kΩ.
- Una fuente de 12 V y una carga de 12 V de menos de 2 A (tira de LED o ventilador).
- Solo baja tensión: no conectes nada de la red de 230 V.

## Conexiones
| Señal | C6 | H2 |
|---|---|---|
| SDA / SCL del INA219 | GPIO10 / GPIO11 | GPIO10 / GPIO11 |
| Puerta del MOSFET (por 100 Ω) | GPIO22 | GPIO22 |
| VIN+ del INA219 | +12 V | +12 V |
| VIN− del INA219 | + de la carga | + de la carga |
| − de la carga | drenador del MOSFET | drenador del MOSFET |
| Fuente del MOSFET, − de 12 V, GND del INA219 | GND | GND |

## Pasos
1. Abre la red del coordinador y sube el programa.
2. Pulsa BOOT para encender la carga; enciéndela y apágala también desde el coordinador.
3. Compara tensión y corriente con un polímetro.

## Debe verse
- `Router en la red; INA219 presente`.
- Cada 2 s, `12.05 V  350.2 mA  4220 mW` (valores de ejemplo) con la carga encendida y ≈ 0 mA apagada.
- En Z2M o ZHA, el enchufe y las tres medidas.
