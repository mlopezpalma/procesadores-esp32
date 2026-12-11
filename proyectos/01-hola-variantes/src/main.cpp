// Capítulo 1 — ¿Qué chip tengo?
// Imprime por el puerto serie el modelo, la revisión, los núcleos,
// la frecuencia y la memoria del ESP32 conectado.
#include <Arduino.h>
#include <esp_chip_info.h>

void setup() {
  Serial.begin(115200);
  delay(1500);  // tiempo para abrir el monitor serie

  esp_chip_info_t info;
  esp_chip_info(&info);
  const bool wifi = info.features & CHIP_FEATURE_WIFI_BGN;
  const bool ble = info.features & CHIP_FEATURE_BLE;
  const bool bt = info.features & CHIP_FEATURE_BT;
  const bool zigbee = info.features & CHIP_FEATURE_IEEE802154;

  Serial.printf("Modelo:     %s (revisión %d)\n",
                ESP.getChipModel(), ESP.getChipRevision());
  Serial.printf("Núcleos:    %d a %lu MHz\n",
                info.cores, (unsigned long)getCpuFrequencyMhz());
  Serial.printf("WiFi:       %s\n", wifi ? "sí" : "no");
  Serial.printf("BLE:        %s\n", ble ? "sí" : "no");
  Serial.printf("BT clásico: %s\n", bt ? "sí" : "no");
  Serial.printf("802.15.4:   %s\n", zigbee ? "sí" : "no");
  Serial.printf("Flash:      %lu KB\n",
                (unsigned long)(ESP.getFlashChipSize() / 1024));
  Serial.printf("RAM libre:  %lu KB\n",
                (unsigned long)(ESP.getFreeHeap() / 1024));
  Serial.printf("PSRAM:      %lu KB\n",
                (unsigned long)(ESP.getPsramSize() / 1024));
  Serial.printf("MAC:        %012llX\n", ESP.getEfuseMac());
  Serial.printf("Núcleo:     Arduino-ESP32 %s, ESP-IDF %s\n",
                ESP_ARDUINO_VERSION_STR, esp_get_idf_version());
}

void loop() {
  Serial.printf("Funcionando desde hace %lu s\n", millis() / 1000);
  delay(5000);
}
