// Configurar la red sin recompilar: portal cautivo con WiFiManager.
// Si no hay red guardada, la placa crea la red «placa-config»; el
// móvil abre la página, eliges la red y escribes la clave y el broker.
// Mantener pulsado BOOT 3 s borra la configuración.
#include <Arduino.h>
#include <WiFi.h>
#include <WiFiManager.h>
#include <Preferences.h>

#if CONFIG_IDF_TARGET_ESP32C3 || CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_BOOT = 9;     // botón BOOT de las placas C3 y C6
#else
constexpr int PIN_BOOT = 0;     // botón BOOT de ESP32, S2 y S3
#endif
constexpr uint32_t PULSACION_BORRAR_MS = 3000;

WiFiManager wm;
Preferences prefs;
char broker[40] = "192.168.1.10";
WiFiManagerParameter paramBroker("broker", "Broker MQTT", broker, 40);

// WiFiManager llama aquí al guardar: se copia el valor a la NVS.
void alGuardar() {
  strlcpy(broker, paramBroker.getValue(), sizeof broker);
  prefs.putString("broker", broker);
  Serial.printf("broker guardado: %s\n", broker);
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  pinMode(PIN_BOOT, INPUT_PULLUP);
  prefs.begin("config", false);
  prefs.getString("broker", broker, sizeof broker);
  paramBroker.setValue(broker, 40);
  WiFi.mode(WIFI_STA);
  wm.addParameter(&paramBroker);
  wm.setSaveParamsCallback(alGuardar);
  wm.setConfigPortalBlocking(false);   // loop() sigue corriendo
  wm.setConfigPortalTimeout(300);      // 5 min y se rinde
  if (wm.autoConnect("placa-config")) {
    Serial.printf("conectada: %s\n", WiFi.localIP().toString().c_str());
  } else {
    Serial.println("portal abierto: únete a la red placa-config");
  }
}

void loop() {
  wm.process();                        // atiende el portal
  static uint32_t pulsadoDesde = 0;
  if (digitalRead(PIN_BOOT) == LOW) {
    if (pulsadoDesde == 0) pulsadoDesde = millis();
    if (millis() - pulsadoDesde > PULSACION_BORRAR_MS) {
      Serial.println("borrando la red guardada y reiniciando");
      wm.resetSettings();
      prefs.clear();
      ESP.restart();
    }
  } else {
    pulsadoDesde = 0;
  }
  static uint32_t ultimo = 0;
  if (millis() - ultimo > 10000) {
    ultimo = millis();
    Serial.printf("%s  broker %s\n",
                  WiFi.isConnected() ? "conectada" : "sin red", broker);
  }
}
