# Prueba en placa — 20e-pms5003-particulas

PMS5003: partículas.

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2.
- Un PMS5003 con su cable de 8 hilos (paso 1,27 mm) o un adaptador.
- Alimentación de 5 V capaz de dar 100 mA más (el pin 5V de la placa por USB sirve).

## Conexiones
| Pin del PMS5003 | ESP32 | S2 | S3 / C3 | C6 | H2 |
|---|---|---|---|---|---|
| 1 VCC | 5V | 5V | 5V | 5V | 5V |
| 2 GND | GND | GND | GND | GND | GND |
| 3 SET | sin conectar | sin conectar | sin conectar | sin conectar | sin conectar |
| 4 RX | GPIO27 | GPIO17 | GPIO5 | GPIO7 | GPIO11 |
| 5 TX | GPIO26 | GPIO18 | GPIO4 | GPIO6 | GPIO10 |

## Pasos
1. Sube el programa y espera 30 s: hasta entonces no imprime datos.
2. Enciende una cerilla y apágala a 1 m del sensor.
3. Escribe `s` (el ventilador se para) y luego `w`.

## Debe verse
- Una línea cada pocos segundos: `s,PM1_ug_m3,PM2_5_ug_m3,PM10_ug_m3,n_0_3um_01L,n_2_5um_01L,tramas_malas`, con `tramas_malas` en 0.
- Con el humo, PM2,5 sube a cientos de µg/m³ y baja en minutos.
- Con `s` dejan de llegar tramas; con `w` vuelven tras 30 s.
- Valores en interior: (pendiente de medir en placa).
