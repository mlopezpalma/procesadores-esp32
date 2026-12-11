/* Lógica del panel, sin pantalla ni red: estado de cada aparato,
 * órdenes MQTT que hay que publicar, mensajes que llegan y curva
 * del día. C puro: la usan el ESP32, el simulador y pytest. */
#pragma once
#include <stdint.h>
#include <stddef.h>
#include "casa.h"

#ifdef __cplusplus
extern "C" {
#endif

#define ESPERA_CONFIRMACION_MS 3000u /* sin respuesta: fallo */
#define HIST_PASO_S 300u             /* un punto cada 5 min */
#define HIST_PUNTOS (86400u / HIST_PASO_S) /* 288 por día */
#define HIST_VACIO INT16_MIN         /* hueco sin datos */

typedef enum { EST_DESCONOCIDO, EST_APAGADO, EST_ENCENDIDO } estado_t;

typedef struct {
  estado_t estado;    /* el último que confirmó el aparato */
  uint8_t brillo;     /* 0–254, solo luces regulables */
  uint8_t pendiente;  /* 1: orden enviada, sin confirmar */
  uint8_t fallo;      /* 1: la última orden no se confirmó */
  uint8_t disponible; /* 0: el aparato dijo «offline» */
  uint32_t t_orden;   /* ms en que se mandó la orden */
} aparato_t;

typedef struct {
  float valor;
  uint8_t valido;
  int16_t dia[HIST_PUNTOS]; /* décimas, media de cada paso */
  int32_t suma;             /* acumulado del paso en curso */
  uint16_t n;               /* muestras del paso en curso */
  int16_t paso;             /* índice del paso en curso */
} sensor_t;

typedef struct {
  aparato_t ap[N_APARATOS];
  sensor_t se[N_SENSORES];
} panel_t;

/* Lo que ha cambiado: un bit por aparato y otro por sensor */
#define CAMBIO_APARATO(i) (1u << (i))
#define CAMBIO_SENSOR(j) (1u << (16 + (j)))

void panel_iniciar(panel_t *p);
/* Prepara la orden: escribe tema y carga y deja el aparato
 * pendiente. brillo < 0: no se toca. Devuelve 0 si no cabe. */
int panel_orden(panel_t *p, int i, int encender, int brillo,
                uint32_t t_ms, char *tema, size_t nt, char *carga,
                size_t nc);
/* Un mensaje MQTT recibido; s_dia: segundo del día (0–86399),
 * o SIN_HORA si aún no hay NTP (no se guarda historial). */
#define SIN_HORA 0xFFFFFFFFu
uint32_t panel_mensaje(panel_t *p, const char *tema,
                       const char *carga, uint32_t s_dia);
/* Vence las órdenes sin confirmar. */
uint32_t panel_tick(panel_t *p, uint32_t t_ms);
/* Tema n-ésimo al que hay que suscribirse (NULL al acabar). */
const char *panel_suscripcion(int n, char *buf, size_t nb);

#ifdef __cplusplus
}
#endif
