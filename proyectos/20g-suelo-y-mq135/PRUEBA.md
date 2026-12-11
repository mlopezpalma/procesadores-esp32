# Prueba en placa — 20g-suelo-y-mq135

Humedad de suelo y MQ-135.

## Material
- Una placa ESP32, S2, S3, C3, C6 o H2.
- Un sensor capacitivo de humedad de suelo (v1.2 o v2.0) y un vaso de agua.
- Un módulo MQ-135 alimentado a 5 V.
- Resistencias de 22 kΩ y 33 kΩ para el divisor.
- Un polímetro para medir la RL del módulo MQ-135 (sin alimentación).

## Conexiones
| Señal | ESP32 | S2 / S3 | C3 | C6 | H2 |
|---|---|---|---|---|---|
| AOUT del sensor de suelo | GPIO34 | GPIO1 | GPIO3 | GPIO2 | GPIO1 |
| AOUT del MQ-135 → 22 kΩ → ADC; 33 kΩ del ADC a GND | GPIO35 | GPIO2 | GPIO4 | GPIO3 | GPIO2 |
| VCC del sensor de suelo | 3V3 | 3V3 | 3V3 | 3V3 | 3V3 |
| VCC del MQ-135 | 5V | 5V | 5V | 5V | 5V |
| GND de los dos | GND | GND | GND | GND | GND |

## Pasos
1. Mide la RL del módulo MQ-135 y cambia `RL` en el programa si no es 20 kΩ.
2. Sube el programa; deja el MQ-135 encendido el máximo tiempo posible (la hoja pide más de 24 h la primera vez).
3. Con la sonda de suelo al aire, escribe `a`; métela en agua hasta la línea marcada y escribe `w`.
4. Clávala en una maceta seca y después riégala.
5. Con el MQ-135 en aire limpio y estable, escribe `r`.

## Debe verse
- Al aire, `suelo_pct` ≈ 0 %; en agua, ≈ 100 %; tras regar, la lectura sube en segundos.
- Los valores de calibración se mantienen tras reiniciar (NVS).
- `Rs_R0` ≈ 1 en aire limpio y menor al acercar alcohol.
- mV de la sonda al aire y en agua: (pendiente de medir en placa).
