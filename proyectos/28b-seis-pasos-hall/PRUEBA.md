# Prueba en placa — 28b-seis-pasos-hall

> **Seguridad.** Motor pequeño y fuente con límite de corriente (empieza por 0,5 A). El programa limita el ciclo al 50 %. Si el motor no gira y la corriente sube, corta la alimentación: la tabla no casa con tus Hall.

## Material
- Placa ESP32, S2, S3, C6 o H2 (el C3 no tiene pines libres suficientes).
- Motor con sensores Hall, puente trifásico con IN y EN por fase (DRV8313 o similar), fuente de 12 V con límite de corriente, tres resistencias de 10 kΩ.

## Conexiones
| Señal | ESP32 | S2 / S3 | C6 | H2 |
|---|---|---|---|---|
| IN1, IN2, IN3 | GPIO25, 26, 27 | GPIO4, 5, 6 | GPIO18, 19, 20 | GPIO10, 11, 12 |
| EN1, EN2, EN3 | GPIO32, 33, 13 | GPIO7, 15, 16 | GPIO21, 22, 23 | GPIO13, 14, 22 |
| Hall A, B, C (con 10 kΩ a 3,3 V) | GPIO34, 35, 36 | GPIO10, 11, 12 | GPIO2, 3, 6 | GPIO1, 2, 3 |
| GND | GND del puente, de los Hall y de la fuente | igual | igual | igual |

## Pasos
1. Con `d 0`, gira el eje a mano despacio y apunta los códigos `hall=` que salen.
2. `d 15`: el motor debe arrancar solo. Si tiembla, corta, cambia dos fases y repite.
3. `r` para invertir el giro; `d 30` para acelerar.

## Debe verse
- Los códigos recorren 101, 100, 110, 010, 011, 001 (o al revés) y nunca 000 ni 111.
- Con `d 15`, el motor gira y `… rpm` es estable (valor pendiente de medir en placa).
