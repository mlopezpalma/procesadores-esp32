// Capítulo 79 — Panel domótico táctil. Waveshare ESP32-S3 de 4,3"
// (800 × 480): sensores, luces Zigbee (Zigbee2MQTT), relés (79b) y
// la curva del día. LVGL vive solo en loop() (núcleo 1); la red,
// en el núcleo 0, y entre los dos solo cruza una cola.
#include <Arduino.h>
#include "pantalla.h"
#include "placa.h"
#include "red.h"
#include "ui_panel.h"

constexpr uint32_t APAGAR_LUZ_MS = 120000;  // salvapantallas: 2 min
static QueueHandle_t cola;
static panel_t casa;                // estado: panel_logica.c

// La interfaz pide una orden: la lógica escribe tema y carga y deja
// el aparato pendiente hasta que confirme (o venza la espera).
static void alOrdenar(int i, int encender, int brillo) {
  char tema[96], carga[64];
  if (panel_orden(&casa, i, encender, brillo, millis(), tema,
                  sizeof tema, carga, sizeof carga)) {
    redPublicar(tema, carga);
    ui_panel_aparato(i, &casa.ap[i]);
  }
}

static void aplicarCambios(uint32_t cambios) {
  for (int i = 0; i < N_APARATOS; i++)
    if (cambios & CAMBIO_APARATO(i)) ui_panel_aparato(i, &casa.ap[i]);
  for (int j = 0; j < N_SENSORES; j++)
    if (cambios & CAMBIO_SENSOR(j)) ui_panel_sensor(j, &casa.se[j]);
}

// Temporizador de LVGL: corre dentro de lv_timer_handler(), en la
// misma tarea que dibuja, así que puede tocar los widgets.
static void alTemporizador(lv_timer_t*) {
  uint32_t sDia = 0;
  char hhmm[8] = "--:--";
  const bool hayHora = redHora(&sDia, hhmm);
  MensajeMqtt m;
  uint32_t cambios = 0;
  while (xQueueReceive(cola, &m, 0) == pdTRUE) {
    cambios |= panel_mensaje(&casa, m.tema, m.carga,
                             hayHora ? sDia : SIN_HORA);
  }
  cambios |= panel_tick(&casa, millis());
  aplicarCambios(cambios);
  ui_panel_barra(hhmm, redEstado());
  static bool luz = true;           // salvapantallas
  const bool quiere = millis() - pantallaUltimoToque() < APAGAR_LUZ_MS;
  if (quiere != luz) placaLuz(luz = quiere);
}

void setup() {
  Serial.begin(115200);
  cola = xQueueCreate(32, sizeof(MensajeMqtt));
  panel_iniciar(&casa);
  pantallaIniciar();
  ui_panel_crear(alOrdenar);
  lv_timer_create(alTemporizador, 100, nullptr);  // 10 veces/s
  redIniciar(cola);
  Serial.printf("PSRAM libre: %u B, SRAM interna libre: %u B\n",
                ESP.getFreePsram(),
                heap_caps_get_free_size(MALLOC_CAP_INTERNAL));
}

void loop() {
  static uint32_t tSeg = millis(), ocupado = 0;
  const uint32_t t0 = micros();
  const uint32_t espera = lv_timer_handler();
  ocupado += micros() - t0;
  if (millis() - tSeg >= 1000) {    // % de un núcleo en LVGL
    tSeg += 1000;
    Serial.printf("LVGL: %lu %% del núcleo 1\n", ocupado / 10000);
    ocupado = 0;
  }
  delay(espera < 5 ? espera : 5);
}
