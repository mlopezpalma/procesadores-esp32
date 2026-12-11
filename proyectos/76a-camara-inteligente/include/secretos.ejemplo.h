// Plantilla de credenciales. Cópiala como secretos.h (que no se sube
// al repositorio) y rellena tus datos. Con WIFI_SSID vacío la cámara
// funciona sin red: detecta y guarda en la microSD.
#pragma once
#define WIFI_SSID ""
#define WIFI_CLAVE ""
#define MQTT_HOST "192.168.1.10"  // IP o nombre del broker
#define MQTT_PUERTO 1883
#define MQTT_USUARIO ""           // vacío: conexión sin usuario
#define MQTT_CLAVE ""
#define WEB_USUARIO "camara"      // la página de la placa pide
#define WEB_CLAVE "cambia-esto"   // usuario y clave (HTTP Basic)
#define ZONA_HORARIA "CET-1CEST,M3.5.0,M10.5.0/3"  // España peninsular
