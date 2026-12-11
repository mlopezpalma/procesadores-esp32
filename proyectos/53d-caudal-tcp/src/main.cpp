// Capítulo 53d — Caudal TCP por Ethernet con iperf3.
// Es el servidor iperf3 mínimo del proyecto 40b (solo TCP, un flujo,
// en los dos sentidos: iperf3 -c IP y iperf3 -c IP -R), con la red por
// cable. NetworkServer y NetworkClient son las clases del núcleo 3.x
// que valen para WiFi y para Ethernet: solo cambia setup().
#include <Arduino.h>
#include <ETH.h>

#ifndef ETH_PHY_TYPE
#error "La variante de la placa no define el PHY (ETH_PHY_TYPE)"
#endif

// Estados del protocolo de control de iperf3 (un byte cada uno)
constexpr uint8_t TEST_START = 1, TEST_RUNNING = 2, TEST_END = 4;
constexpr uint8_t PARAM_EXCHANGE = 9, CREATE_STREAMS = 10;
constexpr uint8_t EXCHANGE_RESULTS = 13, DISPLAY_RESULTS = 14;
constexpr size_t LARGO_COOKIE = 37;
constexpr size_t BLOQUE = 4096;
constexpr uint32_t PLAZO_MS = 5000;   // sin respuesta: se aborta

NetworkServer servidor(5201);
uint8_t bloque[BLOQUE];

// Lee exactamente n bytes o falla tras PLAZO_MS.
bool leer(NetworkClient& c, uint8_t* b, size_t n) {
  uint32_t t0 = millis();
  size_t k = 0;
  while (k < n && c.connected() && millis() - t0 < PLAZO_MS) {
    int r = c.read(b + k, n - k);
    if (r > 0) k += r; else delay(1);
  }
  return k == n;
}

// Mensaje JSON con su longitud en 4 bytes big-endian delante.
bool leerJSON(NetworkClient& c, String& texto) {
  uint8_t l[4];
  if (!leer(c, l, 4)) return false;
  uint32_t n = (l[0] << 24) | (l[1] << 16) | (l[2] << 8) | l[3];
  if (n > 2048) return false;
  texto.reserve(n);
  for (uint32_t i = 0; i < n; i++) {
    uint8_t ch;
    if (!leer(c, &ch, 1)) return false;
    texto += (char)ch;
  }
  return true;
}

void enviarJSON(NetworkClient& c, const char* json) {
  uint32_t n = strlen(json);
  uint8_t l[4] = {uint8_t(n >> 24), uint8_t(n >> 16), uint8_t(n >> 8),
                  uint8_t(n)};
  c.write(l, 4);
  c.write((const uint8_t*)json, n);
}

void estado(NetworkClient& c, uint8_t e) { c.write(&e, 1); }

NetworkClient esperarCliente() {
  uint32_t t0 = millis();
  while (millis() - t0 < PLAZO_MS) {
    NetworkClient c = servidor.accept();
    if (c) return c;
    delay(1);
  }
  return NetworkClient();
}

// Una prueba completa; el cliente de control ya está aceptado.
void prueba(NetworkClient& control) {
  uint8_t cookie[LARGO_COOKIE];
  if (!leer(control, cookie, LARGO_COOKIE)) return;
  estado(control, PARAM_EXCHANGE);
  String param;
  if (!leerJSON(control, param)) return;
  bool inverso = param.indexOf("\"reverse\":true") >= 0;
  estado(control, CREATE_STREAMS);
  NetworkClient datos = esperarCliente();
  if (!datos || !leer(datos, cookie, LARGO_COOKIE)) return;
  datos.setNoDelay(true);
  estado(control, TEST_START);
  estado(control, TEST_RUNNING);
  uint64_t total = 0;
  uint32_t t0 = millis();
  while (control.connected()) {
    if (control.available()) {           // ¿TEST_END del cliente?
      if (control.read() == TEST_END) break;
    }
    if (inverso) {
      total += datos.write(bloque, BLOQUE);  // ESP32 -> PC
    } else {
      int r = datos.read(bloque, BLOQUE);    // PC -> ESP32
      if (r > 0) total += r;
    }
  }
  float segundos = (millis() - t0) / 1000.0f;
  estado(control, EXCHANGE_RESULTS);
  String suyo;
  leerJSON(control, suyo);               // resultados del cliente
  char json[300];
  snprintf(json, sizeof json,
           "{\"cpu_util_total\":0,\"cpu_util_user\":0,"
           "\"cpu_util_system\":0,\"sender_has_retransmits\":0,"
           "\"streams\":[{\"id\":1,\"bytes\":%llu,\"retransmits\":0,"
           "\"jitter\":0,\"errors\":0,\"packets\":0,"
           "\"start_time\":0,\"end_time\":%.3f}]}",
           (unsigned long long)total, segundos);
  enviarJSON(control, json);
  estado(control, DISPLAY_RESULTS);
  uint8_t fin;
  leer(control, &fin, 1);                // IPERF_DONE
  datos.stop();
  Serial.printf("%s: %llu B en %.2f s = %.2f Mbit/s\n",
                inverso ? "ESP32->PC" : "PC->ESP32",
                (unsigned long long)total, segundos,
                total * 8.0 / segundos / 1e6);
}

volatile bool conIP = false;

void setup() {
  Serial.begin(115200);
  Network.onEvent([](arduino_event_id_t ev, arduino_event_info_t) {
    if (ev == ARDUINO_EVENT_ETH_GOT_IP) conIP = true;
  });
  ETH.begin();
  while (!conIP) delay(100);             // solo en el arranque
  servidor.begin();
  Serial.printf("Enlace %u Mbit/s. iperf3 -c %s   (y con -R)\n",
                ETH.linkSpeed(), ETH.localIP().toString().c_str());
}

void loop() {
  NetworkClient control = servidor.accept();
  if (control) {
    prueba(control);
    control.stop();
  }
}
