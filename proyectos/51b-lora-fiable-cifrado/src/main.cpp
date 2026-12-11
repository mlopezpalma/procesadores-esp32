// Capítulo 51, proyecto 51b: LoRa fiable y cifrado entre dos placas.
// Cada trama de datos va cifrada y autenticada con AES-128-GCM. Si
// conoce a su par, la envía a él y espera la confirmación (ACK); si no
// llega, reintenta hasta 3 veces con una espera aleatoria. El par se
// aprende de la primera trama auténtica que se oye. Las tramas
// repetidas se confirman, pero no se entregan dos veces.
#include <Arduino.h>
#include "radio_placa.h"
#include "trama.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr uint32_t PERIODO_MS = 30000;   // un mensaje cada 30 s
constexpr int REINTENTOS = 3;
constexpr float CICLO_TRABAJO = 0.01f;
const uint8_t CLAVE[16] = CLAVE_LORA;

mbedtls_gcm_context gcm;
volatile bool hayAviso = false;
uint8_t yo, par = DIFUSION;              // dirección propia y del par
uint16_t secuencia = 0, ultimaRecibida = 0xFFFF;
uint32_t proximoEnvio = 0, aireAcumuladoMs = 0;

void IRAM_ATTR alAviso() { hayAviso = true; }

// Transmite y espera a que termine (bloquea solo el tiempo en el aire).
void transmitir(const Trama &t) {
  uint8_t buf[256];
  size_t n = sellar(gcm, t, buf);
  aireAcumuladoMs += radio.getTimeOnAir(n) / 1000;
  hayAviso = false;
  radio.startTransmit(buf, n);
  while (!hayAviso) delay(1);
  hayAviso = false;
  radio.finishTransmit();
  radio.startReceive();
}

// Espera una trama auténtica durante ms milisegundos.
bool recibir(Trama &t, uint32_t ms) {
  uint32_t t0 = millis();
  while (millis() - t0 < ms) {
    if (!hayAviso) { delay(1); continue; }
    hayAviso = false;
    uint8_t buf[256];
    size_t n = radio.getPacketLength();
    int16_t e = radio.readData(buf, n);
    radio.startReceive();
    if (e == RADIOLIB_ERR_NONE && abrir(gcm, buf, n, t)) return true;
    Serial.println("<- descartada: CRC o etiqueta GCM no válidos");
  }
  return false;
}

// Envía datos al par con confirmación y reintentos.
void enviarFiable(const char *texto) {
  Trama t{TIPO_DATOS, yo, par, ++secuencia, {}, strlen(texto)};
  memcpy(t.datos, texto, t.largo);
  // Espera del ACK: su tiempo en el aire más un margen de 100 ms
  uint32_t espera = radio.getTimeOnAir(SOBRECARGA) / 1000 + 100;
  for (int intento = 1; intento <= REINTENTOS; intento++) {
    transmitir(t);
    if (par == DIFUSION) return;          // difusión: nadie confirma
    Trama r;
    uint32_t t0 = millis();
    while (millis() - t0 < espera) {
      if (recibir(r, espera) && r.tipo == TIPO_ACK && r.origen == par &&
          r.sec == t.sec) {
        Serial.printf("-> sec %u confirmada al intento %d (%.0f dBm)\n",
                      t.sec, intento, radio.getRSSI());
        return;
      }
    }
    delay(esp_random() % 500);            // evita chocar otra vez
  }
  Serial.printf("-> sec %u sin confirmar tras %d intentos\n", t.sec,
                REINTENTOS);
}

void atender(const Trama &r) {
  if (r.destino != yo && r.destino != DIFUSION) return;   // no es mía
  if (par == DIFUSION) {
    par = r.origen;
    Serial.printf("Par aprendido: %02X\n", par);
  }
  if (r.tipo != TIPO_DATOS) return;
  if (r.destino == yo) {        // confirma aunque sea repetida
    Trama ack{TIPO_ACK, yo, r.origen, r.sec, {}, 0};
    transmitir(ack);
  }
  if (r.sec == ultimaRecibida) return;    // repetida: ya entregada
  ultimaRecibida = r.sec;
  Serial.printf("<- %02X sec %u: «%.*s»  RSSI %.1f dBm  SNR %.2f dB\n",
                r.origen, r.sec, (int)r.largo, (const char *)r.datos,
                radio.getRSSI(), radio.getSNR());
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  yo = (ESP.getEfuseMac() >> 40) & 0xFF;   // último byte de la MAC
  if (yo == DIFUSION) yo = 0xFE;
  mbedtls_gcm_init(&gcm);
  mbedtls_gcm_setkey(&gcm, MBEDTLS_CIPHER_ID_AES, CLAVE, 128);
  int16_t e = iniciarRadio();
  if (e != RADIOLIB_ERR_NONE) {
    Serial.printf("La radio no arranca (código %d)\n", e);
    while (true) delay(1000);
  }
  radio.setIrqAction(alAviso);
  radio.startReceive();
  Serial.printf("Nodo %02X, clave cargada; esperando al par\n", yo);
  proximoEnvio = millis() + 2000 + esp_random() % PERIODO_MS;
}

void loop() {
  Trama r;
  if (recibir(r, 10)) atender(r);
  if ((int32_t)(millis() - proximoEnvio) >= 0) {
    char texto[48];
    snprintf(texto, sizeof texto, "hola de %02X, %lus", yo,
             (unsigned long)(millis() / 1000));
    enviarFiable(texto);
    // Programa el siguiente envío sin pasar del ciclo de trabajo
    uint32_t minimo = aireAcumuladoMs * (1.0f / CICLO_TRABAJO - 1.0f);
    aireAcumuladoMs = 0;
    proximoEnvio = millis() + max(PERIODO_MS, minimo);
  }
}
