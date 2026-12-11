# Prueba en placa — 25c-corriente-ina219

## Material
- Placa ESP32, S3, C6 o H2.
- Módulo INA219 con derivación de 0,1 Ω (fondo de ±3,2 A).
- Módulo TB6612FNG, motor de 12 V con reductora y fuente aparte de 12 V y al menos 3 A; condensador de 100 µF en VM.
- (Con un DRV8833, alimenta a 6 V: su VM máxima es 10,8 V.)

## Conexiones
| Señal | ESP32 | S3 | C6 | H2 |
|---|---|---|---|---|
| IN1 (AIN1) | GPIO18 | GPIO4 | GPIO18 | GPIO10 |
| IN2 (AIN2) | GPIO19 | GPIO5 | GPIO19 | GPIO11 |
| SDA del INA219 | GPIO21 | GPIO8 | GPIO23 | GPIO12 |
| SCL del INA219 | GPIO22 | GPIO9 | GPIO22 | GPIO22 |
| VCC del INA219 | 3V3 | 3V3 | 3V3 | 3V3 |
| GND (común con la fuente del motor) | GND | GND | GND | GND |

Fuente + → VIN+ del INA219 → VIN− → VM del TB6612. PWMA y STBY a 3,3 V.

## Pasos
1. **Seguridad:** el motor arranca solo al encender; sujétalo y no toques el eje.
2. Abre el monitor serie y guarda la salida en un archivo (por ejemplo con `pio device monitor > arranque.csv`).
3. Dibuja `corriente_mA` frente a `t_ms` para los ensayos 1 y 2.
4. Escribe `r` para repetirlo.

## Debe verse
- La cabecera `ensayo,t_ms,ciclo,corriente_mA,tension_V` y 750 filas por ensayo.
- Ensayo 1 (escalón al 50 %): un pico de corriente de varios amperios en los primeros milisegundos que cae en unas decenas de ms; la tensión del bus baja durante el pico. Ensayo 2 (rampa de 0,5 s): sin pico; la corriente se queda en una meseta baja durante la rampa. Valores: pendiente de medir en placa.
- Si sale `No encuentro el INA219 en 0x40`: revisa SDA/SCL, la alimentación y los puentes de dirección A0/A1.
