# PRUEBA — 62g Proxy Bluetooth con ESPHome

## Material
ESP32 DevKitC (o S3, C3, C6); un aparato BLE que Home Assistant conozca, por ejemplo un termómetro Xiaomi con el firmware de pvvx (capítulo de BLE avanzado).

## Conexiones
Sin conexiones: solo la placa.

## Pasos
1. En `repo/esphome`, copia `secrets.ejemplo.yaml` como `secrets.yaml`, pon tu WiFi y genera una clave con `openssl rand -base64 32` para esta placa.
2. `esphome run proxy-ble.yaml` con la placa por USB (la primera vez); después, por la red.
3. En Home Assistant: Ajustes → Dispositivos y servicios; la placa aparece descubierta. Pega la misma clave.

## Debe verse
- En Ajustes → Dispositivos y servicios → Bluetooth aparece el proxy como adaptador remoto.
- Los aparatos BLE que antes no llegaban al servidor aparecen descubiertos.
- En el registro de la placa, las conexiones activas sin pasar de 3.
