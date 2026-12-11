// Plantilla de credenciales. Cópiala como secretos.h (que no se sube
// al repositorio) y rellena tus datos. Con WIFI_SSID vacío el
// programa avisa y no intenta conectar. El canal WiFi del router
// fija el de ESP-NOW: los nodos lo buscan solos.
#pragma once
#define WIFI_SSID ""
#define WIFI_CLAVE ""
#define MQTT_HOST "192.168.1.10"  // IP o nombre del broker
#define MQTT_PUERTO 1883
#define MQTT_USUARIO ""           // vacío: conexión sin usuario
#define MQTT_CLAVE ""
