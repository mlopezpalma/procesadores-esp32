// compartido.h — lo que se pasan las tareas de los dos núcleos.
// Núcleo 1: visión (captura, zonas, red neuronal y decisión).
// Núcleo 0: almacén (JPEG y microSD), red (WiFi, MQTT) y web.
#pragma once
#include <Arduino.h>

constexpr int ANCHO = 320, ALTO = 240;   // QVGA en escala de grises
constexpr int N_FOTOS = 2;               // búferes de foto en PSRAM

struct Foto {                  // núcleo 1 → núcleo 0 (por índice)
  uint8_t* pixeles;            // ANCHO × ALTO, ya con las zonas
  uint32_t evento;
  uint32_t t;                  // s UTC (0 sin hora)
  float p;
  int numero;                  // 1, 2… dentro del evento
};

struct Aviso {                 // núcleo 1 → tarea de red
  uint32_t evento;
  bool inicio;                 // true inicio, false fin
  uint32_t t;
  float p;
  int fotos;
  uint32_t durS;
};

struct Estado {                // lo escribe cada dueño; lo leen todos
  volatile bool armada = true;
  volatile bool privada = false;
  volatile bool persona = false;
  volatile uint32_t eventos = 0;
  volatile uint32_t msInferencia = 0;
  volatile float p = 0;
  volatile float sdLibreMb = 0;
};

extern Foto fotos[N_FOTOS];
extern QueueHandle_t fotosLibres, fotosLlenas, colaAvisos;
extern Estado estado;

// Hora UTC en segundos, o 0 si NTP aún no la ha dado.
inline uint32_t ahoraUtc() {
  time_t t = time(nullptr);
  return t > 1700000000 ? uint32_t(t) : 0;
}
