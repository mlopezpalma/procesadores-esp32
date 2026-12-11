// Copia este archivo como secretos.h (que no se sube al
// repositorio) y rellénalo. Con WIFI_SSID vacío, el panel funciona
// con una casa simulada, sin red.
#pragma once
#define WIFI_SSID ""
#define WIFI_CLAVE ""
#define MQTT_SERVIDOR "192.168.1.10"
#define MQTT_PUERTO 1883
#define MQTT_USUARIO "panel"           // su propio usuario (ACL)
#define MQTT_CLAVE ""
// Zona horaria POSIX de la España peninsular (hora del día)
#define ZONA_HORARIA "CET-1CEST,M3.5.0,M10.5.0/3"
