# Prueba en placa — 44d-sensor-deep-sleep

## Material
- Una placa con WiFi (mejor una C3, C6 o S3 de bajo consumo en reposo) y la pasarela 44c funcionando.
- Opcional: batería LiPo con divisor 1:2 (dos resistencias de 100 kΩ) hacia un pin ADC, y un medidor de corriente (multímetro en serie o un INA219, capítulo de sensores).

## Conexiones
| Señal | ESP32 | S2 | S3 | C3 | C6 |
|---|---|---|---|---|---|
| Punto medio del divisor (si `PIN_BATERIA` ≥ 0) | GPIO34 | GPIO1 | GPIO1 | GPIO1 | GPIO1 |
| Batería → divisor → GND | — | — | — | — | — |

## Pasos
1. Arranca la pasarela 44c y copia la MAC que imprime en `include/secretos.h` del sensor.
2. Baja `PERIODO_S` a 10 para probar, sube y desconecta el USB (con USB el chip no duerme igual).
3. Mira en el PC `mosquitto_sub -t 'libro/espnow/#' -v`.
4. Mide la corriente durante el sueño y durante el despertar.

## Debe verse
- Un mensaje cada 10 s con `"n"` creciente y `"activo_ms"` del ciclo anterior.
- El primer ciclo tarda más (busca el canal); los siguientes, menos.
- `activo_ms` típico y corriente en deep sleep: (pendiente de medir en placa). El capítulo calcula la autonomía con estas dos cifras.
- Si apagas la pasarela, el sensor sigue durmiendo y despertando; al volver la pasarela, los envíos siguen sin tocar el sensor.
