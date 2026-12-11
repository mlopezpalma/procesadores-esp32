# PRUEBA — 54c-maestro-variador

## Material
- Una placa ESP32 (o las otras cinco), un MAX3485, un interruptor y el cableado del bus.
- Un sensor RS-485 de temperatura y humedad (dirección 2, 19 200 8E1) y un variador con Modbus RTU (dirección 3, 19 200 8E1). **Sin motor, o con el motor desacoplado, en la primera prueba.** Sin variador, simúlalo con el ESP32 del 54b o con `python -m modbus.esclavo_simulado --serie …` (cambiando las direcciones).
- **Antes de conectar el variador, cambia en el código `REG_ORDEN`, `REG_CONSIGNA`, `ORDEN_MARCHA`, `ORDEN_PARO` y la escala de la consigna por los de su manual, y activa en el variador su vigilancia de comunicación.**

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|---|
| RO, DI, DE | 26, 27, 25 | 18, 17, 16 | 4, 5, 6 | 4, 5, 6 | 6, 7, 3 | 10, 11, 12 |
| Permiso (a GND = marcha) | 4 | 35 | 17 | 0 | 20 | 0 |

## Pasos
1. Graba con el interruptor abierto. Ciérralo. Calienta el sensor con la mano.
2. Desconecta el sensor del bus. Vuelve a conectarlo.
3. Quita la alimentación del ESP32 con el variador en marcha.

## Debe verse
- `T 23,… °C  HR …  permiso 0  paro 0,00 Hz`; con permiso y T ≥ 26 °C, `MARCHA` y una consigna entre 20 y 50 Hz que sube con la temperatura.
- Sin sensor: `Error en la ficha 1: E0 Timeout` y, al tercer fallo, `paro`.
- Sin ESP32: el variador para por su vigilancia de comunicación en el tiempo que le hayas configurado.
