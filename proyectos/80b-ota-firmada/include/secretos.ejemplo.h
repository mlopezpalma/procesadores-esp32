// Copia este archivo como secretos.h (que no se sube al
// repositorio) y rellénalo. Sin WIFI_SSID solo se hace la autoprueba
// del verificador de firmas.
#pragma once
#define WIFI_SSID ""
#define WIFI_CLAVE ""
// Firmware firmado (firmar_ota.py) en un servidor HTTPS de tu red
#define URL_OTA "https://192.168.1.10:8443/firmware-firmado.bin"
// CA que firmó el certificado de ese servidor (certificados.sh):
// la placa solo se fía de ella (raíz fijada).
#define CA_SERVIDOR \
  "-----BEGIN CERTIFICATE-----\n" \
  "...\n" \
  "-----END CERTIFICATE-----\n"
