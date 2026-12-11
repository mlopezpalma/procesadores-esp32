// Plantilla de credenciales. Cópiala como secretos.h (no se sube al
// repositorio). El token es de solo escritura y de un solo bucket:
// créalo en InfluxDB con «influx auth create --write-bucket <id>».
#pragma once
#define WIFI_SSID ""
#define WIFI_CLAVE ""
#define INFLUX_URL "http://192.168.1.10:8086"
#define INFLUX_ORG "casa"
#define INFLUX_BUCKET "libro"
#define INFLUX_TOKEN ""
#define SALA "salon"              // etiqueta: dónde está la placa
