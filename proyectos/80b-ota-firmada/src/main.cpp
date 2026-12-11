// Capítulo 80 — OTA firmada con vuelta atrás. La placa solo instala
// un firmware firmado con la clave privada que corresponde a
// clave_publica.h, descargado por HTTPS con la CA fijada. Una imagen
// nueva arranca «a prueba» y se valida solo si pasa la autoprueba;
// si no, el cargador vuelve a la anterior. No toca ningún eFuse.
#include <Arduino.h>
#include <HTTPClient.h>
#include <NetworkClientSecure.h>
#include <SHA2Builder.h>
#include <Update.h>
#include <WiFi.h>
#include <esp_ota_ops.h>
#include "clave_publica.h"
#include "prueba_firmada.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr size_t FIRMA = 512;            // relleno fijo (Updater.cpp)
constexpr uint32_t PLAZO_AUTOPRUEBA_MS = 60000;

// El núcleo valida la imagen nueva en initArduino() salvo que esta
// función débil devuelva true: así la decisión es nuestra.
extern "C" bool verifyRollbackLater() { return true; }

// Verifica datos || firma con la misma clase que usa Update.
static bool firmaValida(const uint8_t* firmado, size_t n) {
  if (n <= FIRMA) return false;
  UpdaterECDSAVerifier v((const uint8_t*)CLAVE_PUBLICA_PEM,
                         sizeof CLAVE_PUBLICA_PEM, HASH_SHA256);
  SHA256Builder h;
  h.begin();
  h.add(firmado, n - FIRMA);
  h.calculate();
  return v.verify(&h, firmado + n - FIRMA, FIRMA);
}

// Autoprueba del verificador: la firma buena pasa y una copia con
// un solo bit cambiado no.
static bool autopruebaFirma() {
  static uint8_t copia[sizeof PRUEBA_FIRMADA];
  memcpy(copia, PRUEBA_FIRMADA, sizeof copia);
  const bool buena = firmaValida(copia, sizeof copia);
  copia[3] ^= 0x01;                      // un bit del mensaje
  const bool mala = firmaValida(copia, sizeof copia);
  Serial.printf("Firma buena: %s; con un bit cambiado: %s\n",
                buena ? "ACEPTADA" : "rechazada",
                mala ? "ACEPTADA" : "rechazada");
  return buena && !mala;
}

static bool descargarEInstalar() {
  NetworkClientSecure tls;
  tls.setCACert(CA_SERVIDOR);            // raíz fijada: sin setInsecure
  HTTPClient http;
  if (!http.begin(tls, URL_OTA)) return false;
  const int codigo = http.GET();
  const int total = http.getSize();
  if (codigo != HTTP_CODE_OK || total <= (int)FIRMA) {
    Serial.printf("GET %d, %d B\n", codigo, total);
    http.end();
    return false;
  }
  UpdaterECDSAVerifier v((const uint8_t*)CLAVE_PUBLICA_PEM,
                         sizeof CLAVE_PUBLICA_PEM, HASH_SHA256);
  // Antes de begin(): Update calcula el SHA-256 al escribir y
  // comprueba la firma en end(); si falla, no marca la ranura.
  if (!Update.installSignature(&v) || !Update.begin(total)) {
    Serial.printf("Update: %s\n", Update.errorString());
    http.end();
    return false;
  }
  const size_t escritos = Update.writeStream(*http.getStreamPtr());
  http.end();
  if (escritos != (size_t)total || !Update.end()) {
    Serial.printf("OTA rechazada: %s\n", Update.errorString());
    return false;
  }
  Serial.println("Firma válida: la imagen nueva arrancará a prueba");
  return true;
}

void setup() {
  Serial.begin(115200);
  delay(2000);
  const esp_partition_t* activa = esp_ota_get_running_partition();
  esp_ota_img_states_t est = ESP_OTA_IMG_UNDEFINED;
  esp_ota_get_state_partition(activa, &est);
  const bool aPrueba = est == ESP_OTA_IMG_PENDING_VERIFY;
  Serial.printf("Ranura %s, %s\n", activa->label,
                aPrueba ? "A PRUEBA" : "validada");
  const bool firmaOk = autopruebaFirma();
  bool redOk = false;
  if (strlen(WIFI_SSID) > 0) {
    WiFi.begin(WIFI_SSID, WIFI_CLAVE);
    const uint32_t t0 = millis();
    while (WiFi.status() != WL_CONNECTED &&
           millis() - t0 < PLAZO_AUTOPRUEBA_MS) {
      delay(100);                         // solo en el arranque
    }
    redOk = WiFi.status() == WL_CONNECTED;
  }
  // La imagen a prueba se queda si el verificador funciona y, si
  // hay red configurada, si conecta. Si no, vuelta atrás.
  if (aPrueba) {
    if (firmaOk && (redOk || strlen(WIFI_SSID) == 0)) {
      esp_ota_mark_app_valid_cancel_rollback();
      Serial.println("Imagen validada");
    } else {
      Serial.println("Autoprueba fallida: vuelvo a la anterior");
      esp_ota_mark_app_invalid_rollback_and_reboot();
    }
  }
  Serial.println("Escribe OTA para buscar e instalar el firmware");
}

void loop() {
  if (Serial.available()) {
    const String orden = Serial.readStringUntil('\n');
    if (orden.startsWith("OTA") && WiFi.status() == WL_CONNECTED &&
        descargarEInstalar()) {
      delay(500);
      ESP.restart();
    }
  }
  delay(10);
}
