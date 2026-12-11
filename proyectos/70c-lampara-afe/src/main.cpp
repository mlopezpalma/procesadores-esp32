// Capítulo de voz, proyecto 70c — Lámpara que obedece a la voz, con
// el AFE de ESP-SR sin la capa ESP_SR de Arduino, para ver sus piezas:
//   feed():  tramas entrelazadas de los dos micrófonos («MM»)
//   fetch(): un canal limpio + VAD + WakeNet + nivel en dBFS
//   MultiNet7 (inglés) reconoce la orden tras «Hi, ESP».
// La lámpara es un LED por PWM (LEDC) en GPIO4; con un MOSFET puede
// ser una tira de LED de 12 V. Una tarea alimenta el AFE en el
// núcleo 0 y otra detecta en el núcleo 1.
#include <Arduino.h>
#include "ESP_I2S.h"
#include "esp_afe_sr_iface.h"
#include "esp_afe_sr_models.h"
#include "esp_mn_iface.h"
#include "esp_mn_models.h"
extern "C" {
#include "esp_mn_speech_commands.h"
#include "flite_g2p.h"
#include "model_path.h"
}

constexpr int PIN_BCLK = 5, PIN_WS = 6, PIN_DIN = 15;  // dos INMP441
constexpr int PIN_LUZ = 4;            // LED con 330 Ω, o puerta MOSFET
constexpr uint32_t FS = 16000;        // lo único que admite el AFE
constexpr uint32_t PWM_HZ = 5000;
constexpr uint8_t PWM_BITS = 10;

enum Orden { ENCENDER, APAGAR, SUBIR, BAJAR };
struct Frase { Orden id; const char* texto; };
static const Frase FRASES[] = {
    {ENCENDER, "turn on the light"}, {ENCENDER, "switch on the light"},
    {APAGAR, "turn off the light"},  {APAGAR, "switch off the light"},
    {SUBIR, "brighter"},             {BAJAR, "dimmer"},
};

I2SClass i2s;
const esp_afe_sr_iface_t* afe = nullptr;
esp_afe_sr_data_t* afeDatos = nullptr;
esp_mn_iface_t* mn = nullptr;
model_iface_data_t* mnDatos = nullptr;
int brillo = 0;                       // 0…100 %

void aplica(int orden) {
  if (orden == ENCENDER) brillo = 100;
  if (orden == APAGAR) brillo = 0;
  if (orden == SUBIR) brillo = min(100, brillo + 25);
  if (orden == BAJAR) brillo = max(0, brillo - 25);
  ledcWrite(PIN_LUZ, brillo * ((1 << PWM_BITS) - 1) / 100);
  Serial.printf("Lámpara al %d %%\n", brillo);
}

// Núcleo 0: lee tramas estéreo del I2S y se las da al AFE
void alimentar(void*) {
  const int n = afe->get_feed_chunksize(afeDatos);
  const int canales = afe->get_feed_channel_num(afeDatos);  // 2
  const size_t bytes = n * canales * sizeof(int16_t);
  int16_t* buf = (int16_t*)heap_caps_malloc(bytes, MALLOC_CAP_INTERNAL);
  for (;;) {
    i2s.readBytes((char*)buf, bytes);  // el reloj del I2S marca el paso
    afe->feed(afeDatos, buf);
  }
}

// Núcleo 1: saca el audio limpio y decide
void detectar(void*) {
  bool escuchando = false;
  int tramas = 0, conVoz = 0;
  const int n = afe->get_fetch_chunksize(afeDatos);
  for (;;) {
    afe_fetch_result_t* r = afe->fetch(afeDatos);
    if (!r || r->ret_value == ESP_FAIL) continue;
    tramas++;
    if (r->vad_state == VAD_SPEECH) conVoz++;
    if (!escuchando && r->wakeup_state == WAKENET_DETECTED) {
      escuchando = true;
      afe->disable_wakenet(afeDatos);   // ahora manda MultiNet
      mn->clean(mnDatos);
      Serial.println("«Hi, ESP»: te escucho");
    } else if (escuchando) {
      const esp_mn_state_t e = mn->detect(mnDatos, r->data);
      if (e == ESP_MN_STATE_DETECTED) {
        esp_mn_results_t* res = mn->get_results(mnDatos);
        Serial.printf("Orden %d (p = %.2f): %s\n", res->command_id[0],
                      res->prob[0], res->string);
        aplica(res->command_id[0]);
      }
      if (e != ESP_MN_STATE_DETECTING) {  // orden o fin del plazo
        escuchando = false;
        afe->enable_wakenet(afeDatos);
      }
    }
    if (tramas * n >= (int)FS) {          // ≈ 1 s
      Serial.printf("VAD: voz en %d de %d tramas | %.1f dBFS\n", conVoz,
                    tramas, r->data_volume);
      tramas = conVoz = 0;
    }
  }
}

void setup() {
  Serial.begin(115200);
  ledcAttach(PIN_LUZ, PWM_HZ, PWM_BITS);
  i2s.setPins(PIN_BCLK, PIN_WS, -1, PIN_DIN);
  // dos micrófonos: L/R a GND (izquierdo) y a 3V3 (derecho)
  i2s.begin(I2S_MODE_STD, FS, I2S_DATA_BIT_WIDTH_16BIT,
            I2S_SLOT_MODE_STEREO);
  srmodel_list_t* modelos = esp_srmodel_init("model");
  afe_config_t* cfg =
      afe_config_init("MM", modelos, AFE_TYPE_SR, AFE_MODE_LOW_COST);
  afe_config_print(cfg);                // qué etapas ha activado
  afe = esp_afe_handle_from_config(cfg);
  afeDatos = afe->create_from_config(cfg);
  afe_config_free(cfg);
  afe->print_pipeline(afeDatos);
  char* nombre = esp_srmodel_filter(modelos, ESP_MN_PREFIX,
                                    ESP_MN_ENGLISH);
  mn = esp_mn_handle_from_name(nombre);
  mnDatos = mn->create(nombre, 6000);   // 6 s para decir la orden
  esp_mn_commands_alloc(mn, mnDatos);
  for (const Frase& f : FRASES) {       // texto → fonemas → orden
    char* fonemas = flite_g2p(f.texto, 1);
    esp_mn_commands_phoneme_add(f.id, f.texto, fonemas);
    free(fonemas);
  }
  esp_mn_commands_update();
  xTaskCreatePinnedToCore(alimentar, "alimentar", 4096, nullptr, 5,
                          nullptr, 0);
  xTaskCreatePinnedToCore(detectar, "detectar", 8192, nullptr, 5,
                          nullptr, 1);
  Serial.println("Di «Hi, ESP» y luego «turn on the light»");
}

void loop() { vTaskDelay(pdMS_TO_TICKS(1000)); }
