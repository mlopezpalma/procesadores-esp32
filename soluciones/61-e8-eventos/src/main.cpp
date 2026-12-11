// Ejercicio 61.8 — El 61a, que además anota su arranque en la
// medida «eventos» (texto), para verlo como anotación en Grafana.
// 61a — BME280 → InfluxDB 2 por HTTP, por lotes y con marca NTP.
// Mide cada 10 s, junta 6 medidas (1 min) y las manda en una sola
// petición POST /api/v2/write. Si InfluxDB no contesta, el lote va
// a LittleFS (pendientes.h) con su hora original y se reenvía al
// volver. 429 y 503: espera lo que diga Retry-After.
#include <Arduino.h>
#include <WiFi.h>
#include <HTTPClient.h>
#include <Wire.h>
#include <Adafruit_BME280.h>
#include "lineas.h"
#include "pendientes.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_SDA = 21, PIN_SCL = 22;
#elif CONFIG_IDF_TARGET_ESP32S2 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_SDA = 8, PIN_SCL = 9;
#elif CONFIG_IDF_TARGET_ESP32C3 || CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_SDA = 6, PIN_SCL = 7;   // 8 y 9 son de arranque
#endif
constexpr uint8_t DIR_BME280 = 0x76;      // SDO a GND
constexpr uint32_t PERIODO_MS = 10000;    // una medida cada 10 s
constexpr uint32_t POR_LOTE = 6;          // 6 × 10 s = 1 lote/min
constexpr time_t HORA_VALIDA = 1700000000;  // NTP ya contestó

Adafruit_BME280 bme;
String lote, placa;
uint32_t enLote = 0, ultimaMedida = 0;
uint32_t esperaDesde = 0, esperaMs = 0;   // pausa por Retry-After

String destino() {
  return String(INFLUX_URL) + "/api/v2/write?org=" + INFLUX_ORG +
         "&bucket=" + INFLUX_BUCKET + "&precision=s";
}

// Una petición. cuerpo es un String o un File (se lee a trozos).
// Devuelve el código HTTP, o negativo si no hubo respuesta.
template <typename Cuerpo>
int enviar(Cuerpo& cuerpo, size_t largo) {
  HTTPClient http;
  const char* cabeceras[] = {"Retry-After"};
  http.setTimeout(5000);
  http.begin(destino());
  http.addHeader("Authorization", String("Token ") + INFLUX_TOKEN);
  http.addHeader("Content-Type", "text/plain; charset=utf-8");
  http.collectHeaders(cabeceras, 1);
  int codigo;
  if constexpr (std::is_same_v<Cuerpo, File>) {
    codigo = http.sendRequest("POST", &cuerpo, largo);
  } else {
    codigo = http.POST(cuerpo);
  }
  if (codigo == 429 || codigo == 503) {     // «vuelve dentro de N s»
    long s = http.header("Retry-After").toInt();
    esperaDesde = millis();
    esperaMs = 1000UL * (s > 0 ? s : 30);
  } else if (codigo >= 400) {
    Serial.printf("InfluxDB %d: %s\n", codigo,
                  http.getString().c_str());
  }
  http.end();
  return codigo;
}

// Primero lo pendiente (más viejo), después el lote nuevo. Si algo
// falla, el lote nuevo se guarda detrás: el orden se conserva.
void vaciar() {
  // La resta de millis() sigue bien aunque el contador dé la vuelta.
  bool red = WiFi.isConnected() && millis() - esperaDesde >= esperaMs;
  if (red && pendientes::tamano() > 0) {
    File f = LittleFS.open(pendientes::RUTA, "r");
    int c = enviar(f, f.size());
    f.close();
    if (c == 204 || c == 400) pendientes::borrar();  // 400: no se
    red = c == 204;                                 // arregla solo
  }
  int c = red ? enviar(lote, lote.length()) : -1;
  if (c != 204 && c != 400) pendientes::guardar(lote, enLote);
  Serial.printf("lote de %lu líneas: %d; pendientes %u B, "
                "perdidas %lu\n", (unsigned long)enLote, c,
                (unsigned)pendientes::tamano(),
                (unsigned long)pendientes::perdidas);
  lote = "";
  enLote = 0;
}

// Una sola vez, en cuanto hay hora: el punto «eventos» va en el
// mismo lote que las medidas. Etiqueta placa: el panel filtra por
// ella igual que en «ambiente».
bool anotado = false;
void anotarArranque(time_t ahora) {
  Linea<> e;
  e.medida("eventos");
  e.etiqueta("placa", placa.c_str());
  e.campoTexto("texto", "arranque v1.0");
  e.marca((uint64_t)ahora);
  if (e.ok()) {
    lote += e.c_str();
    lote += '\n';
    anotado = true;
  }
}

void medir() {
  time_t ahora = time(nullptr);
  if (ahora < HORA_VALIDA) return;   // sin hora no se guarda nada
  if (!anotado) anotarArranque(ahora);
  float t = bme.readTemperature();
  if (isnan(t)) return;              // sin sensor: «nan» daría un 400
  Linea<> l;
  l.medida("ambiente");
  l.etiqueta("placa", placa.c_str());   // claves en orden alfabético
  l.etiqueta("sala", SALA);
  l.campo("temp", t, 2);
  l.campo("hum", bme.readHumidity(), 1);
  l.campo("pres", bme.readPressure() / 100.0, 1);   // hPa
  l.campoEntero("rssi", WiFi.RSSI());
  l.marca((uint64_t)ahora);          // segundos: precision=s
  if (!l.ok()) return;
  lote += l.c_str();
  lote += '\n';
  if (++enLote >= POR_LOTE) vaciar();
}

void setup() {
  Serial.begin(115200);
  Wire.begin(PIN_SDA, PIN_SCL);
  if (!bme.begin(DIR_BME280, &Wire)) {
    Serial.println("No encuentro el BME280: revisa SDA, SCL y SDO");
  }
  LittleFS.begin(true);              // true: formatea si está vacío
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  // Hora de Madrid con su horario de verano; NTP en segundo plano.
  configTzTime("CET-1CEST,M3.5.0,M10.5.0/3", "pool.ntp.org");
  uint8_t mac[6];
  WiFi.macAddress(mac);
  char id[7];
  snprintf(id, sizeof id, "%02x%02x%02x", mac[3], mac[4], mac[5]);
  placa = id;
  lote.reserve(POR_LOTE * 128);
}

void loop() {
  if (millis() - ultimaMedida >= PERIODO_MS) {
    ultimaMedida = millis();
    medir();
  }
}
