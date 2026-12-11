// Plantilla de credenciales. Cópiala como secretos.h (que no se sube
// al repositorio) y rellena tus datos.
// Para TLS: genera los certificados con repo/infra/certificados.sh,
// copia tls_<placa>.h como include/tls_placa.h y usa «mqtts://…:8883».
#pragma once
#define WIFI_SSID ""
#define WIFI_CLAVE ""
#define MQTT_URI "mqtt://192.168.1.10:1883"
#define MQTT_USUARIO ""           // vacío: sin usuario (o TLS mutuo)
#define MQTT_CLAVE ""
