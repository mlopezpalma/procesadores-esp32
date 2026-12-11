# PRUEBA — 62f Medidor de energía Modbus con ESPHome

## Material
ESP32 DevKitC; transceptor MAX3485; medidor Eastron SDM120 (de fábrica: dirección 1, 2400 baudios 8N1); resistencias de 120 Ω y 2 × 390 Ω; condensador de 100 nF. **La parte de 230 V del medidor la instala un electricista.**

## Conexiones
| Señal | ESP32 |
|---|---|
| RO | GPIO26 |
| DI | GPIO27 |
| DE y /RE | GPIO25 |
| VCC | 3V3 |

## Pasos
1. En `repo/esphome`, copia `secrets.ejemplo.yaml` como `secrets.yaml`, pon tu WiFi y genera una clave con `openssl rand -base64 32` para esta placa.
2. `esphome run medidor-casa.yaml` con la placa por USB (la primera vez); después, por la red.
3. En Home Assistant: Ajustes → Dispositivos y servicios; la placa aparece descubierta. Pega la misma clave.

## Debe verse
- En el registro, una lectura de los cinco registros cada 10 s, sin «timeout».
- Tensión ≈ 230 V, Frecuencia ≈ 50 Hz, y Potencia y Corriente según la carga.
- Energía aparece como fuente en Ajustes → Paneles → Energía.
