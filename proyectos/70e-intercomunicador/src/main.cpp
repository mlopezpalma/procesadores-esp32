// Capítulo de voz, proyecto 70e — Intercomunicador por WiFi con
// cancelación de eco acústico (AEC). Cada 16 ms: se leen 256 muestras
// del micrófono, se resta el eco del altavoz con un NLMS de 256
// coeficientes (la referencia es lo que se mandó al altavoz, retrasado
// RETARDO_ECO muestras), se envía a la otra placa por UDP y se
// reproduce un bloque recibido. Teclas: a activa/quita el AEC.
#include <Arduino.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include "dsp_libro.h"
#include "pines.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr uint32_t FS = 16000;
constexpr int N = 256;              // 16 ms por paquete
constexpr int L = 256;              // 16 ms de cola de eco
constexpr int RETARDO_ECO = 640;    // DMA de salida + aire: ajústalo
constexpr int HISTORIA = 2048;      // potencia de 2 > RETARDO_ECO + N
constexpr int JITTER = 8;           // paquetes en cola: 128 ms
constexpr float GANANCIA = 8.0f;

struct __attribute__((packed)) Paquete {
  char marca[2] = {'I', 'C'};
  uint16_t secuencia = 0;
  int16_t m[N];
};
audio::Cadena cadena;
WiFiUDP udp;
dsp::FiltroNLMS aec;
float w[L], memoria[2 * L];
float mic[N], salida[N], historia[HISTORIA];
int16_t cola[JITTER][N];
int entra = 0, sale = 0, enCola = 0, escrito = 0;
Paquete envio, recibido;
bool aecActivo = true;
double eMic = 0, eSal = 0;
int bloques = 0, dobleHabla = 0, perdidos = 0;

void recibe() {                     // no bloquea: lo que haya llegado
  while (udp.parsePacket() == (int)sizeof(Paquete)) {
    udp.read((uint8_t*)&recibido, sizeof recibido);
    if (recibido.marca[0] != 'I' || enCola == JITTER) {
      perdidos++;
      continue;
    }
    memcpy(cola[entra], recibido.m, sizeof cola[0]);
    entra = (entra + 1) % JITTER;
    enCola++;
  }
}

void setup() {
  Serial.begin(115200);
  aec.inicia(w, memoria, L);
  aec.mu = 0.3f;
  aec.geigel = 0.5f;                // habla cerca si |d| > ½·máx|x|
  aec.retencion = 480;              // 30 ms congelado tras detectarlo
  if (!cadena.inicia(PINES, FS, 4, N)) Serial.println("Sin I2S");
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  while (WiFi.status() != WL_CONNECTED) delay(200);
  WiFi.setSleep(false);             // sin ahorro: menos latencia
  udp.begin(PUERTO_VOZ);
  Serial.printf("70e en %s; hablo con %s\n",
                WiFi.localIP().toString().c_str(), OTRA_IP);
}

void loop() {                       // el ritmo lo marca el I2S
  cadena.lee(mic, N);
  recibe();
  // 1) lo que va al altavoz, y su copia en la historia (referencia)
  for (int i = 0; i < N; i++) {
    salida[i] = enCola ? cola[sale][i] / 32768.0f : 0.0f;
    historia[(escrito + i) & (HISTORIA - 1)] = salida[i];
  }
  if (enCola) {
    sale = (sale + 1) % JITTER;
    enCola--;
  }
  // 2) restar el eco: ref = lo que salió RETARDO_ECO muestras antes
  for (int i = 0; i < N; i++) {
    const float d = mic[i] * GANANCIA;
    const int j = (escrito + i - RETARDO_ECO) & (HISTORIA - 1);
    const float e = aecActivo ? aec.paso(historia[j], d) : d;
    if (aec.doble_habla) dobleHabla++;
    eMic += d * d;
    eSal += e * e;
    const float v = constrain(e, -1.0f, 1.0f);
    envio.m[i] = (int16_t)lrintf(v * 32767.0f);
  }
  escrito = (escrito + N) & (HISTORIA - 1);
  udp.beginPacket(OTRA_IP, PUERTO_VOZ);
  udp.write((const uint8_t*)&envio, sizeof envio);
  udp.endPacket();
  envio.secuencia++;
  cadena.escribe(salida, N);
  if (++bloques == (int)(FS / N)) { // ≈ 1 s
    Serial.printf("AEC %s | atenuación %.1f dB | doble habla %d %% | "
                  "cola %d | perdidos %d\n",
                  aecActivo ? "sí" : "no",
                  10 * log10((eMic + 1e-12) / (eSal + 1e-12)),
                  dobleHabla * 100 / (int)FS, enCola, perdidos);
    eMic = eSal = 0;
    bloques = dobleHabla = 0;
  }
  if (Serial.available() && Serial.read() == 'a')
    aecActivo = !aecActivo;
}
