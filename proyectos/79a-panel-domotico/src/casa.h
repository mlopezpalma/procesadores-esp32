/* La casa que ve el panel: aparatos que se mandan y sensores que se
 * leen, con sus temas MQTT. C puro: lo usan el ESP32, el simulador
 * del PC y las pruebas pytest. Cambia aquí tus nombres y temas. */
#pragma once

typedef enum {
  TIPO_LUZ_Z2M, /* luz Zigbee a través de Zigbee2MQTT (JSON) */
  TIPO_RELE     /* relé de un ESP32 (79b): "ON"/"OFF" en texto */
} tipo_aparato_t;

typedef struct {
  const char *nombre; /* lo que se lee en la pantalla */
  tipo_aparato_t tipo;
  const char *tema;   /* Z2M: nombre del aparato; relé: tema base */
  int regulable;      /* 1: tiene brillo (0–254 en Z2M) */
} aparato_cfg_t;

typedef struct {
  const char *nombre;
  const char *tema;  /* tema MQTT donde se publica */
  const char *clave; /* clave dentro del JSON, o NULL si es texto */
  const char *unidad;
  int historial;     /* 1: se guarda la curva del día */
} sensor_cfg_t;

#define N_APARATOS 5
#define N_SENSORES 4
#define PREFIJO_Z2M "zigbee2mqtt/"
#define TEMA_DISPONIBLE_RELES "casa/nodo-reles/disponible"

static const aparato_cfg_t APARATOS[N_APARATOS] = {
    {"Luz del salón", TIPO_LUZ_Z2M, "salon/lampara", 1},
    {"Luz de la cocina", TIPO_LUZ_Z2M, "cocina/techo", 0},
    {"Mesilla", TIPO_LUZ_Z2M, "dormitorio/mesilla", 1},
    {"Riego", TIPO_RELE, "casa/nodo-reles/r1", 0},
    {"Ventilador", TIPO_RELE, "casa/nodo-reles/r2", 0},
};

static const sensor_cfg_t SENSORES[N_SENSORES] = {
    {"Salón", "zigbee2mqtt/salon/sensor", "temperature", "°C", 1},
    {"Humedad", "zigbee2mqtt/salon/sensor", "humidity", "%", 0},
    {"Exterior", "casa/exterior/temperatura", 0, "°C", 1},
    {"Consumo", "casa/energia/potencia", 0, "W", 0},
};
