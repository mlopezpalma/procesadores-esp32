// Capítulo 42, proyecto 42d: varias placas coordinadas por MQTT.
// - Cada placa se apunta en libro/grupo/miembros/<id> (retenido) y su
//   last will es un mensaje vacío retenido, que borra la entrada.
// - Todas ven la lista; la de identificador menor es la líder y marca
//   el compás con un «tic» cada segundo.
// - El botón de cualquier placa cambia la escena de todas a la vez.
#include <Arduino.h>
#include <WiFi.h>
#include <espMqttClient.h>
#include <set>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif
#include "red.h"

#if CONFIG_IDF_TARGET_ESP32C3 || CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_BOTON = 9;    // BOOT
#else
constexpr int PIN_BOTON = 0;    // BOOT
#endif
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_LED = 26;
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr int PIN_LED = 18;
#else
constexpr int PIN_LED = 4;
#endif
constexpr const char* GRUPO = "libro/grupo";

espMqttClient mqtt;
String yo, temaYo;
std::set<String> miembros;      // identificadores con entrada retenida
SemaphoreHandle_t cerrojo;      // miembros se toca desde dos tareas
volatile uint8_t escena = 0;    // 0 apagado, 1 fijo, 2 parpadeo
volatile uint32_t tics = 0;
volatile bool conectado = false;
uint32_t ultimoIntento = 0, ultimoTic = 0;

bool soyLider() {
  xSemaphoreTake(cerrojo, portMAX_DELAY);
  bool lider = !miembros.empty() && *miembros.begin() == yo;
  xSemaphoreGive(cerrojo);
  return lider;
}

void alConectar(bool) {
  conectado = true;
  mqtt.subscribe((String(GRUPO) + "/miembros/+").c_str(), 1);
  mqtt.subscribe((String(GRUPO) + "/escena").c_str(), 1);
  mqtt.subscribe((String(GRUPO) + "/tic").c_str(), 0);
  mqtt.publish(temaYo.c_str(), 1, true, "1");   // me apunto
}

void alDesconectar(espMqttClientTypes::DisconnectReason) {
  conectado = false;
}

void alRecibir(const espMqttClientTypes::MessageProperties&,
               const char* tema, const uint8_t* datos, size_t largo,
               size_t, size_t) {
  String t(tema);
  String prefijo = String(GRUPO) + "/miembros/";
  if (t.startsWith(prefijo)) {
    String id = t.substring(prefijo.length());
    xSemaphoreTake(cerrojo, portMAX_DELAY);
    if (largo == 0) {
      miembros.erase(id);         // vacío: se fue (o su last will)
    } else {
      miembros.insert(id);
    }
    size_t n = miembros.size();
    xSemaphoreGive(cerrojo);
    Serial.printf("Miembros: %u (%s %s)\n", (unsigned)n, id.c_str(),
                  largo ? "entra" : "sale");
  } else if (t.endsWith("/escena") && largo == 1) {
    escena = (datos[0] - '0') % 3;
    Serial.printf("Escena %u\n", escena);
  } else if (t.endsWith("/tic")) {
    tics = tics + 1;
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_BOTON, INPUT_PULLUP);
  pinMode(PIN_LED, OUTPUT);
  cerrojo = xSemaphoreCreateMutex();
  red::iniciar(WIFI_SSID, WIFI_CLAVE);
  yo = red::idPlaca();
  temaYo = String(GRUPO) + "/miembros/" + yo;
  static String id = "grupo-" + yo;
  mqtt.setServer(MQTT_HOST, MQTT_PUERTO)
      .setClientId(id.c_str())
      .setKeepAlive(10)
      .setWill(temaYo.c_str(), 1, true, "")  // vacío y retenido
      .onConnect(alConectar)
      .onDisconnect(alDesconectar)
      .onMessage(alRecibir);
  if (strlen(MQTT_USUARIO) > 0) {
    mqtt.setCredentials(MQTT_USUARIO, MQTT_CLAVE);
  }
  Serial.printf("Soy %s\n", yo.c_str());
}

void loop() {
  bool wifi = red::mantener();
  if (wifi && !conectado && millis() - ultimoIntento > 5000) {
    ultimoIntento = millis();
    mqtt.connect();
  }
  // Botón: flanco de bajada con 50 ms de antirrebote.
  static bool antes = true;
  static uint32_t tCambio = 0;
  bool ahora = digitalRead(PIN_BOTON);
  if (ahora != antes && millis() - tCambio > 50) {
    tCambio = millis();
    antes = ahora;
    if (!ahora && conectado) {
      char e[2] = {char('0' + (escena + 1) % 3), 0};
      mqtt.publish((String(GRUPO) + "/escena").c_str(), 1, true, e);
    }
  }
  // La líder marca el compás para todas.
  if (conectado && soyLider() && millis() - ultimoTic >= 1000) {
    ultimoTic = millis();
    mqtt.publish((String(GRUPO) + "/tic").c_str(), 0, false, "t");
  }
  // Escena 2: el LED cambia con cada tic, así que parpadean a la vez.
  bool led = escena == 1 || (escena == 2 && (tics & 1));
  digitalWrite(PIN_LED, led);
  delay(5);
}
