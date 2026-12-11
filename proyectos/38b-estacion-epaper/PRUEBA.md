# Prueba en placa — 38b-estacion-epaper

## Material
- El módulo de 2,9" de 38a y, si lo tienes, un BME280 por I2C (sin él, los datos son simulados).
- Para medir el consumo: un multímetro en serie con la batería o un medidor de corriente (capítulo de bajo consumo). Una placa sin LED de alimentación ni conversor USB-serie siempre encendido.

## Conexiones
| Señal | ESP32 | S2 / S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|
| Panel | como 38a | como 38a | como 38a | como 38a | como 38a |
| BME280 SDA | 21 | 4 | 0 | 22 | 12 |
| BME280 SCL | 22 | 5 | 1 | 23 | 22 |

## Pasos
1. Para probar deprisa, cambia `PERIODO_US` a 30 s; súbelo y abre el monitor.
2. Deja pasar siete despertares.
3. Mide la corriente dormido y despierto (pendiente de medir en placa) y apunta los `despierto … ms`.
4. Prueba `HIBERNAR_PANEL = true` y compara.

## Debe verse
- `completo` en el primer despertar y en el 6.º, 12.º…; `parcial` en los demás.
- La pantalla mantiene la temperatura, la HR, los extremos y la gráfica mientras la placa duerme.
- Si tras un despertar la imagen sale con basura, el RST del panel no se mantuvo alto durante el sueño: revisa `gpio_hold_en`.
