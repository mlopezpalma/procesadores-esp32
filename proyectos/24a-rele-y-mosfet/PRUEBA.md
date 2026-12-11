# Prueba en placa — 24a-rele-y-mosfet

> **Seguridad.** Esta prueba solo usa 5 V y 12 V. No conectes el contacto del relé a la red de 230 V: si alguna vez hace falta, se hace con un módulo certificado, en caja cerrada y por personal cualificado. Monta siempre con la fuente de 12 V apagada.

## Material
- Placa ESP32, S2, S3, C3, C6 o H2.
- Relé Songle SRD-05VDC-SL-C (bobina de 5 V), transistor 2N2222A, resistencia de base de 680 Ω y diodo 1N4007 en antiparalelo con la bobina (cátodo a +5 V). Vale también un módulo de relé con su transistor y su diodo.
- MOSFET AO3400A (en placa adaptadora SOT-23), resistencia de puerta de 100 Ω y de 100 kΩ de puerta a masa.
- Tira LED de 12 V (≤ 2 A) y fuente de 12 V aparte. Fuente de 5 V aparte para la bobina si la placa no la da con holgura.
- Polímetro; osciloscopio si lo tienes.

## Conexiones
| Señal | ESP32 | S2 / S3 / C3 | C6 | H2 |
|---|---|---|---|---|
| PIN_TIRA → 100 Ω → puerta del AO3400A | GPIO18 | GPIO4 | GPIO18 | GPIO10 |
| PIN_RELE → 680 Ω → base del 2N2222A | GPIO19 | GPIO5 | GPIO19 | GPIO11 |
| Fuente de 12 V (−), fuente de 5 V (−), fuente del MOSFET y emisor | GND común | GND común | GND común | GND común |

La tira va entre +12 V y el drenador del AO3400A; la fuente del MOSFET, a masa. La bobina va entre +5 V y el colector del 2N2222A, con el 1N4007 en paralelo (cátodo a +5 V).

## Pasos
1. Sube el programa con las fuentes de potencia apagadas y abre el monitor serie a 115200 baudios.
2. Enciende las fuentes. Escribe `r1` y `r0` varias veces; después, dos órdenes en menos de 200 ms.
3. Escribe `b 10`, `b 50` y `b 100`. Mide la tensión drenador-fuente con la tira al 100 %.
4. Con el osciloscopio, mira el colector del 2N2222A al escribir `r0`.

## Debe verse
- `Relé ENCENDIDO` / `Relé apagado` y el clic del relé; con dos órdenes seguidas, `Relé: demasiado seguido, orden ignorada`.
- `Tira: 50 % -> ciclo 223 de 1023` y un fundido suave de 1 s.
- En el colector, al apagar, un escalón de unos 5,8 V que dura unos 2–3 ms (sin el pico de cientos de voltios). Valores exactos: pendiente de medir en placa.
- VDS con la tira al 100 %: menos de 0,1 V con 2 A (pendiente de medir en placa). El AO3400A, apenas templado al tacto.
