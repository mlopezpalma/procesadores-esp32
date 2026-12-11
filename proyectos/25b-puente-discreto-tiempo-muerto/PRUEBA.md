# Prueba en placa — 25b-puente-discreto-tiempo-muerto

## Material
- Placa ESP32, S3, C6 o H2.
- Osciloscopio de 4 canales o analizador lógico de ≥ 24 MHz.
- **Primera prueba sin potencia:** ni excitador ni transistores.
- Para la segunda prueba (opcional y solo con experiencia en electrónica de potencia): dos excitadores de medio puente con entradas HIN/LIN separadas y una entrada de habilitación, cuatro MOSFET, fuente aparte con limitación de corriente, condensador de bus y masa común.

## Conexiones
| Señal | ESP32 | S3 | C6 | H2 |
|---|---|---|---|---|
| HIN rama A | GPIO18 | GPIO4 | GPIO18 | GPIO10 |
| LIN rama A | GPIO19 | GPIO5 | GPIO19 | GPIO11 |
| HIN rama B | GPIO21 | GPIO6 | GPIO20 | GPIO12 |
| LIN rama B | GPIO22 | GPIO7 | GPIO21 | GPIO22 |
| EN del excitador | GPIO23 | GPIO15 | GPIO22 | GPIO23 |
| GND | GND | GND | GND | GND |

Comprueba en el esquema de tu placa que saca esos pines; ninguno es de arranque según `variantes.json`.

## Pasos
1. Sube el programa. Al arrancar, EN debe estar a 0.
2. Escribe `0`, `50`, `-50`, `100`, `f` y `l`, y mira las cuatro salidas.
3. Mide en cada rama el hueco entre la bajada de HIN y la subida de LIN, y al revés.
4. **No conectes potencia** hasta haber visto que HIN y LIN de una misma rama nunca están a 1 a la vez, en ningún estado.

## Debe verse
- `media +50,0 %: A 300 y B 100 de 400 ticks` al escribir `50`.
- Rama A a 75 % y rama B a 25 %, las dos de 20 kHz y empezando a la vez.
- En cada rama, LIN es HIN invertida con un hueco de 1 µs a 0 en cada conmutación (valor exacto: pendiente de medir en placa).
- Con `f`: HIN de las dos ramas a 0 y LIN a 1. Con `l`: EN a 0. Que el freno por fuerza de nivel deja LIN a 1 tras el tiempo muerto está pendiente de medir en placa.
