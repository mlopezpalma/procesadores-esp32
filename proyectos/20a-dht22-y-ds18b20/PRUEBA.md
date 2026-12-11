# Prueba en placa — 20a-dht22-y-ds18b20

DHT22 y DS18B20.

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2.
- Un DHT22 (AM2302) y una resistencia de 10 kΩ (si el módulo no la trae).
- Un DS18B20 (encapsulado TO-92 o sonda estanca) y una resistencia de 4,7 kΩ.
- Un vaso de agua con hielo (opcional).

## Conexiones
| Señal | ESP32 | S2 / S3 / C3 / H2 | C6 |
|---|---|---|---|
| DATA del DHT22 (pull-up de 10 kΩ a 3V3) | GPIO4 | GPIO4 | GPIO2 |
| DQ del DS18B20 (pull-up de 4,7 kΩ a 3V3) | GPIO25 | GPIO5 | GPIO3 |
| VDD de los dos | 3V3 | 3V3 | 3V3 |
| GND de los dos | GND | GND | GND |

## Pasos
1. Sube el programa y abre el monitor serie a 115 200 baudios.
2. Deja los dos sensores juntos 10 min y compara las temperaturas.
3. Escribe `9`, `0`, `1` y `2` y observa el tiempo de espera que imprime y el paso de la temperatura.
4. Mete la sonda DS18B20 en agua con hielo y mide cuánto tarda en bajar.

## Debe verse
- La ROM del DS18B20 (8 bytes, el primero 28) y `alimentación por VDD`.
- Una línea CSV cada 2,5 s: `ms,T_DHT22_C,HR_DHT22_pct,T_DS18B20_C,bits`.
- Con 9 bits, `espera 94 ms` y la temperatura en pasos de 0,5 °C; con 12 bits, `espera 750 ms` y pasos de 0,0625 °C.
- Diferencia entre las dos temperaturas tras 10 min: (pendiente de medir en placa).
- Sin la pull-up del DHT22: `# DHT22: trama mala` y `nan`.
