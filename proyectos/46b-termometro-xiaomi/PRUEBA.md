# PRUEBA — 46b-termometro-xiaomi

## Material
- Placa con BLE.
- Uno o varios Xiaomi LYWSD03MMC con el firmware pvvx/ATC (formato «Custom» o «atc1441»), o una segunda placa con 46i, que emite el mismo formato.

## Conexiones
| Elemento | Conexión |
|---|---|
| Placa | solo USB |

## Pasos
1. Graba y abre el monitor.
2. Acerca el termómetro y espera un minuto.
3. Cambia el formato del termómetro (pvvx a atc1441) con la página de configuración del firmware.

## Debe verse
- Una línea por medida nueva: `a4:c1:38:xx:xx:xx pvvx    22,24 °C  53,2 %  2762 mV  80 % n=20 rssi=-NN`.
- La misma medida no se repite aunque el anuncio llegue varias veces (el contador `n` no cambia).
- Con atc1441 la humedad sale en % enteros y la temperatura con una cifra decimal.
