# Prueba en placa — 73a-estacion-nodo

## Material
- Una placa ESP32-C3 (o ESP32, S2, S3, C6). Para medir el consumo dormido, una placa sin LED de alimentación ni conversor USB-serie siempre encendido.
- Módulos BME280, SCD41 (o SCD40) y BH1750 por I2C; panel de 2,9" GDEY029T94.
- Celda 18650 con protección, regulador de 3,3 V de bajo consumo, dos resistencias de 1 MΩ y un condensador de 100 nF.
- Un PC con la base de servicios del capítulo 60 y las series del 61 (`infra/estacion`), o al menos Mosquitto.

## Conexiones
| Señal | ESP32 | S2 / S3 | C3 | C6 |
|---|---|---|---|---|
| SDA | 21 | 4 | 0 | 22 |
| SCL | 22 | 5 | 1 | 23 |
| Divisor de batería | 34 | 1 | 3 | 2 |
| Panel SCK / MOSI / CS | 18 / 23 / 5 | 12 / 11 / 10 | 4 / 6 / 7 | 6 / 7 / 18 |
| Panel DC / RST / BUSY | 17 / 16 / 4 | 9 / 8 / 7 | 5 / 10 / 20 | 19 / 20 / 21 |

## Pasos
1. Copia `include/secretos.ejemplo.h` como `include/secretos.h` y rellénalo. Para probar deprisa, baja `PERIODO_S` a 30 en `include/config.h`.
2. Sube el programa y abre el monitor; en el PC: `mosquitto_sub -h <broker> -t 'libro/+/meteo' -t 'homeassistant/device/#' -v`.
3. Deja pasar siete despertares. Apunta los `despierto … ms` del monitor y el campo `ms` de la carga.
4. Con el amperímetro en serie con la celda, mide la corriente dormido y despierto (pendiente de medir en placa).
5. Cambia el punto de acceso de canal: el primer despertar debe tardar más y los siguientes volver a ser cortos.

## Debe verse
- En el primer despertar, el descubrimiento retenido en `homeassistant/device/meteo_<placa>/config` y la medida en `libro/<placa>/meteo`, sin `co2`.
- Desde el segundo, `co2` en la carga (el del disparo del ciclo anterior).
- La pantalla con T, HR, presión, CO₂, luz, batería y la gráfica de 3 h; refresco completo en los despertares 1, 6, 12…
- En Home Assistant, el dispositivo «Estación meteorológica» con siete sensores; en Grafana, el panel importado.
