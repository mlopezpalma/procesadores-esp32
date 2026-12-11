// 14c: micrófono PDM. En el ESP32 y el S3 el periférico trae un
// filtro PDM->PCM y entrega muestras de 16 bits. En el C3, el C6 y
// el H2 solo llegan los bits PDM en crudo (16 por palabra) y este
// programa los filtra con un CIC de orden 4 que diezma por 64.
// Imprime el nivel en dBFS de cada bloque de 1024 muestras PCM.
#include <Arduino.h>
#include <ESP_I2S.h>
#include "pines_i2s.h"

constexpr uint32_t FS_PCM = 16000;  // muestras PCM por segundo
constexpr int N_PCM = 1024;         // muestras por bloque
constexpr float FONDO = 32768;      // 2^15: fondo de escala

I2SClass i2s;
int16_t pcm[N_PCM];

#if SOC_I2S_SUPPORTS_PDM2PCM
// --- el periférico filtra: se leen muestras PCM directamente ---
constexpr bool FILTRO_HW = true;
bool empezar() {
  return i2s.begin(I2S_MODE_PDM_RX, FS_PCM, I2S_DATA_BIT_WIDTH_16BIT,
                   I2S_SLOT_MODE_MONO);
}
bool leerBloque() {
  return i2s.readBytes((char*)pcm, sizeof(pcm)) == sizeof(pcm);
}
#else
// --- PDM en crudo y filtro CIC por software ---
constexpr bool FILTRO_HW = false;
constexpr int R = 64;                     // 64 bits PDM por muestra
constexpr uint32_t F_PDM = FS_PCM * R;    // 1,024 MHz de reloj PDM
constexpr int ORDEN = 4;                  // integradores y peines
int32_t integ[ORDEN], peine[ORDEN];
int contador = 0;
uint16_t palabras[N_PCM * R / 16];        // 16 bits PDM por palabra

bool empezar() {
  // en modo crudo, la frecuencia es la del reloj PDM (ESP-IDF,
  // i2s_pdm.h); compruébala con el analizador lógico en CLK
  return i2s.begin(I2S_MODE_PDM_RX, F_PDM, I2S_DATA_BIT_WIDTH_16BIT,
                   I2S_SLOT_MODE_MONO);
}

// Un bit PDM entra en el CIC; devuelve true si sale una muestra
inline bool cic(int bit, int16_t& salida) {
  int32_t v = bit ? 1 : -1;
  for (int j = 0; j < ORDEN; j++) v = integ[j] += v;  // se desbordan
  if (++contador < R) return false;                  // sin problema:
  contador = 0;                                      // los peines lo
  for (int j = 0; j < ORDEN; j++) {                  // deshacen
    int32_t previo = peine[j];
    peine[j] = v;
    v -= previo;
  }
  // ganancia R^ORDEN = 2^24: se pasa a 16 bits con signo
  salida = (int16_t)constrain(v >> 9, -32768, 32767);
  return true;
}

bool leerBloque() {
  size_t n_bytes = sizeof(palabras);
  if (i2s.readBytes((char*)palabras, n_bytes) != n_bytes) return false;
  int n = 0;
  for (size_t p = 0; p < sizeof(palabras) / 2; p++)
    for (int k = 15; k >= 0; k--)  // orden de los bits: compruébalo
      if (cic((palabras[p] >> k) & 1, pcm[n]) && n < N_PCM - 1) n++;
  return true;
}
#endif

void setup() {
  Serial.begin(115200);
  delay(500);
  i2s.setPinsPdmRx(PIN_PDM_CLK, PIN_PDM_DIN);
  if (!empezar()) {
    Serial.println("No arranca el PDM");
    while (true) delay(1000);
  }
  Serial.printf("PDM: CLK=%d DATA=%d, filtro %s\n", PIN_PDM_CLK,
                PIN_PDM_DIN,
                FILTRO_HW ? "del periférico" : "CIC por software");
}

void loop() {
  if (!leerBloque()) return;
  double media = 0, suma2 = 0;
  for (int k = 0; k < N_PCM; k++) media += pcm[k];
  media /= N_PCM;
  for (int k = 0; k < N_PCM; k++) {
    double v = pcm[k] - media;
    suma2 += v * v;
  }
  float rms = sqrt(suma2 / N_PCM);
  float dbfs = 20 * log10f(rms * sqrtf(2) / FONDO + 1e-9f);
  Serial.printf("%6.1f dBFS\n", dbfs);
}
