// Envío del 78a. En LoRaWAN, la unión OTAA se hace una vez: la sesión
// (contadores, canales, claves derivadas) vive en la memoria RTC y
// sobrevive al deep sleep; los nonces de la unión, en la NVS, para que
// un corte de batería no repita un DevNonce (que TTN rechazaría).
#include "envio.h"
#include <Preferences.h>
#include "radio_placa.h"

#if defined(PLACA_S3_SX1262)
// Los pines de la radio, repetidos para el esquema y comprobados aquí
constexpr int ESQ_LORA_SCK = 12, ESQ_LORA_MISO = 13, ESQ_LORA_MOSI = 11;
constexpr int ESQ_LORA_CS = 10, ESQ_LORA_RST = 4;
constexpr int ESQ_LORA_DIO1 = 5, ESQ_LORA_BUSY = 6;
static_assert(ESQ_LORA_SCK == PIN_LORA_SCK &&
                  ESQ_LORA_MISO == PIN_LORA_MISO &&
                  ESQ_LORA_MOSI == PIN_LORA_MOSI &&
                  ESQ_LORA_CS == PIN_LORA_CS &&
                  ESQ_LORA_RST == PIN_LORA_RST &&
                  ESQ_LORA_DIO1 == PIN_LORA_DIO1 &&
                  ESQ_LORA_BUSY == PIN_LORA_BUSY,
              "el esquema del 78a no casa con radio_placa.h del 51a");
#endif
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

#if defined(MODO_P2P)
int32_t enviar(const uint8_t* carga, size_t largo) {
  uint8_t trama[2 + 32];
  const uint64_t mac = ESP.getEfuseMac();
  trama[0] = uint8_t(mac >> 32);       // identificador de 16 bits
  trama[1] = uint8_t(mac >> 40);
  memcpy(trama + 2, carga, largo);
  const int16_t e = radio.transmit(trama, largo + 2);
  if (e != RADIOLIB_ERR_NONE) return -1;
  return radio.getTimeOnAir(largo + 2) / 1000;   // µs → ms
}

bool iniciarEnvio() { return iniciarRadio() == RADIOLIB_ERR_NONE; }

#else
RTC_DATA_ATTR uint8_t sesion[RADIOLIB_LORAWAN_SESSION_BUF_SIZE];
RTC_DATA_ATTR bool haySesion = false;
static uint64_t joinEUI = LORAWAN_JOIN_EUI, devEUI = LORAWAN_DEV_EUI;
static uint8_t appKey[] = LORAWAN_APP_KEY, nwkKey[] = LORAWAN_NWK_KEY;
static LoRaWANNode nodo(&radio, &EU868);

static void guardarNonces(uint8_t* b, size_t n) {
  Preferences p;
  p.begin("lorawan", false);
  p.putBytes("nonces", b, n);
  p.end();
}
static void leerNonces(uint8_t* b, size_t n) {
  Preferences p;
  p.begin("lorawan", true);
  if (p.getBytes("nonces", b, n) != n) memset(b, 0, n);
  p.end();
}
static void guardarSesion(uint8_t* b, size_t n) {
  memcpy(sesion, b, n);
  haySesion = true;
}
static void leerSesion(uint8_t* b, size_t n) {
  if (haySesion) memcpy(b, sesion, n);
  else memset(b, 0, n);
}

bool iniciarEnvio() {
  if (iniciarRadio() != RADIOLIB_ERR_NONE) return false;
  nodo.setCallbackStorePersistence(guardarNonces);
  nodo.setCallbackRestorePersistence(leerNonces);
  nodo.setCallbackStoreSession(guardarSesion);
  nodo.setCallbackRestoreSession(leerSesion);
  if (nodo.beginOTAA(joinEUI, devEUI, nwkKey, appKey) !=
      RADIOLIB_ERR_NONE) return false;
  nodo.loadBuffers();   // sin nada guardado falla, y da igual
  const int16_t e = nodo.activateOTAA();
  Serial.printf("# LoRaWAN: %s\n",
                e == RADIOLIB_LORAWAN_SESSION_RESTORED ? "sesión en RTC"
                : e == RADIOLIB_LORAWAN_NEW_SESSION    ? "unión nueva"
                                                       : "sin unión");
  return e == RADIOLIB_LORAWAN_SESSION_RESTORED ||
         e == RADIOLIB_LORAWAN_NEW_SESSION;
}

int32_t enviar(const uint8_t* carga, size_t largo) {
  const int16_t e = nodo.sendReceive(carga, largo, 1);
  if (e < RADIOLIB_ERR_NONE) return -1;
  return nodo.getLastToA();    // ms
}
#endif

void dormirRadio() { radio.sleep(); }
