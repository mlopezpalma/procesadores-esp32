// Capítulo 46i — Sensor con pila que solo anuncia: despierta cada
// PERIODO_S segundos, mide, emite unos pocos anuncios no conectables
// con los datos y vuelve a deep sleep. Usa el formato «custom» del
// firmware pvvx (servicio 0x181A), así que el escáner 46b lo lee
// como si fuera un termómetro Xiaomi.
// El núcleo 3.3.13 no trae activado el ahorro automático de energía
// (CONFIG_PM_ENABLE), así que dormir entre anuncios es deep sleep.
#include <Arduino.h>
#include <NimBLEDevice.h>
#include <esp_mac.h>
#include <esp_sleep.h>

constexpr uint32_t PERIODO_S = 10;      // un dato cada 10 s
constexpr uint16_t INTERVALO = 32;      // 32 x 0,625 ms = 20 ms
constexpr uint32_t ANUNCIANDO_MS = 50;  // unos 3 eventos de anuncio

RTC_DATA_ATTR uint8_t contador = 0;  // sobrevive al deep sleep
volatile bool terminado = false;

void dormir() {
  esp_sleep_enable_timer_wakeup(uint64_t(PERIODO_S) * 1000000ULL);
  esp_deep_sleep_start();  // no vuelve: el chip arranca de nuevo
}

void setup() {
  const uint32_t t0 = millis();
  contador++;
  NimBLEDevice::init("");

  // 15 bytes del formato pvvx: MAC al revés, T (0,01 °C), HR
  // (0,01 %), mV, % de pila, contador y flags; todo little-endian.
  uint8_t mac[6];
  esp_read_mac(mac, ESP_MAC_BT);
  const float t = temperatureRead();
  const int16_t temp = isnan(t) ? 0 : int16_t(lroundf(t * 100));
  const uint16_t humedad = 0;     // sin sensor de humedad
  const uint16_t mv = 3000;       // sin medidor de pila: fijo
  uint8_t d[15];
  for (int i = 0; i < 6; i++) d[i] = mac[5 - i];
  memcpy(d + 6, &temp, 2);
  memcpy(d + 8, &humedad, 2);
  memcpy(d + 10, &mv, 2);
  d[12] = 100;
  d[13] = contador;
  d[14] = 0;

  NimBLEAdvertisementData datos;
  datos.setServiceData(NimBLEUUID(uint16_t(0x181A)), d, sizeof d);
  NimBLEAdvertising* a = NimBLEDevice::getAdvertising();
  a->setConnectableMode(BLE_GAP_CONN_MODE_NON);
  a->setAdvertisementData(datos);
  a->setMinInterval(INTERVALO);
  a->setMaxInterval(INTERVALO);
  a->setAdvertisingCompleteCallback(
      [](NimBLEAdvertising*) { terminado = true; });
  a->start(ANUNCIANDO_MS);  // se para solo al cabo de 50 ms
  // Sin monitor serie: imprimir gasta tiempo despierto. Para
  // depurar, compila con -DDEPURAR.
#ifdef DEPURAR
  Serial.begin(115200);
  Serial.printf("n=%u T=%.2f despierto %lu ms hasta anunciar\n",
                contador, temp / 100.0f, millis() - t0);
#else
  (void)t0;
#endif
}

void loop() {
  if (terminado) dormir();
  if (millis() > 2000) dormir();  // seguro: nunca más de 2 s despierto
}
