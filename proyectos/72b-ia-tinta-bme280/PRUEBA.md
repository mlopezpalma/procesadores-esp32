# Prueba en placa — 72b-ia-tinta-bme280

## Material
- ESP32-C3 DevKitM-1, pantalla de 2,9" GDEY029T94 (SSD1680) y módulo BME280 con *pull-ups* en SDA y SCL.

## Conexiones
| Módulo | Pin | ESP32-C3 |
|---|---|---|
| Pantalla | DIN / CLK / CS | GPIO6 / GPIO4 / GPIO7 |
| Pantalla | DC / RST / BUSY | GPIO5 / GPIO10 / GPIO3 |
| BME280 | SDA / SCL | GPIO0 / GPIO1 |
| Los dos | VCC / GND | 3V3 / GND |

## Pasos
1. Graba y deja la placa encendida. Para no esperar 10 min, cambia `PERIODO_SUENO_US` a 30 s solo para la prueba.
2. Observa siete despertares seguidos.
3. Graba el código original de `ia-original/` (con el nombre de clase arreglado, como en el ejercicio del capítulo) y compara.

## Debe verse
- Temperatura y humedad en la pantalla; refresco completo (parpadeo blanco y negro) en el primer despertar y en el sexto, parcial en los demás.
- Con el original arreglado solo en la clase: la pantalla no cambia (RST y CS retenidos) o no responde (DC usado como MISO). Pendiente de comprobar en placa.
