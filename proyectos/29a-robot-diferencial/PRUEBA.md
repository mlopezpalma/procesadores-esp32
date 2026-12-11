# Prueba en placa — 29a-robot-diferencial

## Material
- Chasis diferencial con dos motorreductores con encoder (11 pulsos por vuelta, 30:1, o parecidos; cambia `cuentasVuelta` si no), ruedas de unos 65 mm y rueda loca.
- Puente H doble TB6612FNG o DRV8833, batería de 3 celdas con interruptor y fusible de 2 A.
- Placa ESP32, S3, C6 o H2; una cinta métrica y cinta de carrocero para marcar el suelo.

## Conexiones
| Señal | ESP32 | S3 | C6 | H2 |
|---|---|---|---|---|
| Puente izquierdo IN1 / IN2 | GPIO18 / 19 | GPIO4 / 5 | GPIO18 / 19 | GPIO10 / 11 |
| Puente derecho IN1 / IN2 | GPIO25 / 26 | GPIO15 / 16 | GPIO20 / 21 | GPIO12 / 13 |
| Encoder izquierdo A / B | GPIO32 / 33 | GPIO6 / 7 | GPIO6 / 7 | GPIO1 / 0 |
| Encoder derecho A / B | GPIO4 / 23 | GPIO17 / 18 | GPIO2 / 3 | GPIO4 / 5 |
| GND | común con el puente, los encoders y la batería | común | común | común |

## Pasos
1. Con el robot en el aire, escribe `v 0.1 0`: las dos ruedas deben girar hacia delante y la telemetría `o …` debe mostrar x creciendo. Si una rueda gira al revés, intercambia sus cables de motor; si x baja o θ cambia, intercambia A y B del encoder de ese lado.
2. `s` para parar y `0` para poner la pose a cero. Pon el robot en el suelo sobre una marca.
3. `v 0.2 0` durante unos 5 s y `s`: mide con la cinta lo que ha avanzado de verdad y compáralo con la x de la telemetría.
4. `v 0 1.5` hasta que la telemetría marque θ ≈ 62,8 rad (10 vueltas) y `s`: mira cuánto ha girado de verdad. Si se queda corto, la vía real es mayor que 0,150 m.
5. `0` y `c 1`: recorre un cuadrado de 1 m y escribe `# llegado`. Mide dónde ha acabado respecto a la marca de salida.
6. Apunta el `# calculo maximo … us` que se imprime cada 5 s.

## Debe verse
- `# control en el núcleo 1, resto en el 0` (en C6 y H2, núcleo 0 los dos).
- Avance y giro medidos frente a la odometría: (pendiente de medir en placa).
- Error de cierre del cuadrado: (pendiente de medir en placa).
- Tiempo de cálculo máximo muy por debajo de 5000 µs: (pendiente de medir en placa).

**Seguridad:** prueba primero con el robot en el aire; batería con fusible; desconecta la batería, no la placa, si un motor se embala.
