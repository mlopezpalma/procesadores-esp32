// Capítulo 18, proyecto a — Ethernet con un W5500 por SPI.
// La biblioteca ETH del núcleo 3.x usa el driver de ESP-IDF: el W5500
// hace de MAC y PHY, y la pila TCP/IP (lwIP) corre en el ESP32. El
// programa espera la IP por DHCP, imprime los datos del enlace y cada
// 30 s descarga una página por HTTP midiendo tiempo y bytes.
#include <Arduino.h>
#include <ETH.h>
#include <SPI.h>

// Pines SPI del capítulo de SPI más INT y RST del módulo
#if CONFIG_IDF_TARGET_ESP32
constexpr int SCK_ = 18, MISO_ = 19, MOSI_ = 23, CS = 4, INT_ = 21,
              RST = 22;
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr int SCK_ = 36, MISO_ = 37, MOSI_ = 35, CS = 34, INT_ = 33,
              RST = 38;
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr int SCK_ = 12, MISO_ = 13, MOSI_ = 11, CS = 10, INT_ = 14,
              RST = 9;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int SCK_ = 6, MISO_ = 5, MOSI_ = 7, CS = 10, INT_ = 3,
              RST = 4;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int SCK_ = 6, MISO_ = 2, MOSI_ = 7, CS = 18, INT_ = 3,
              RST = 22;
#else  // ESP32-H2
constexpr int SCK_ = 4, MISO_ = 0, MOSI_ = 5, CS = 1, INT_ = 2,
              RST = 3;
#endif
constexpr char SERVIDOR[] = "example.com";   // cualquier web HTTP

static volatile bool conIP = false;

static void alEvento(arduino_event_id_t ev) {
  switch (ev) {
    case ARDUINO_EVENT_ETH_START:
      ETH.setHostname("esp32-w5500");
      break;
    case ARDUINO_EVENT_ETH_CONNECTED:
      Serial.println("Enlace arriba (cable y autonegociación)");
      break;
    case ARDUINO_EVENT_ETH_GOT_IP:
      Serial.printf("IP %s  máscara %s  puerta %s\n",
                    ETH.localIP().toString().c_str(),
                    ETH.subnetMask().toString().c_str(),
                    ETH.gatewayIP().toString().c_str());
      Serial.printf("MAC %s  %u Mbit/s  %s dúplex\n",
                    ETH.macAddress().c_str(), ETH.linkSpeed(),
                    ETH.fullDuplex() ? "completo" : "semi");
      conIP = true;
      break;
    case ARDUINO_EVENT_ETH_DISCONNECTED:
      Serial.println("Enlace caído: ¿cable?");
      conIP = false;
      break;
    default:
      break;
  }
}

// Descarga la página raíz y mide el tiempo y los bytes recibidos
static void descargar() {
  NetworkClient cliente;
  cliente.setTimeout(5000);
  const uint32_t t0 = millis();
  if (!cliente.connect(SERVIDOR, 80)) {
    Serial.println("No conecta: ¿DNS o salida a Internet?");
    return;
  }
  const uint32_t t1 = millis();
  cliente.printf("GET / HTTP/1.1\r\nHost: %s\r\n"
                 "Connection: close\r\n\r\n", SERVIDOR);
  size_t bytes = 0;
  uint8_t buf[512];
  while (cliente.connected() || cliente.available()) {
    const int n = cliente.read(buf, sizeof buf);
    if (n > 0) bytes += n;
    if (millis() - t0 > 10000) break;      // límite de seguridad
  }
  const uint32_t t2 = millis();
  Serial.printf("HTTP: conexión %lu ms, %u bytes en %lu ms\n",
                (unsigned long)(t1 - t0), unsigned(bytes),
                (unsigned long)(t2 - t1));
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  Network.onEvent(alEvento);
  SPI.begin(SCK_, MISO_, MOSI_);
  // Dirección PHY 1 (como en el ejemplo del núcleo); reloj SPI de
  // 20 MHz, el valor por defecto de ETH_PHY_SPI_FREQ_MHZ
  if (!ETH.begin(ETH_PHY_W5500, 1, CS, INT_, RST, SPI)) {
    Serial.println("ETH.begin falló: revisa CS, RST y la alimentación");
  }
}

void loop() {
  static uint32_t ultimo = 0;
  if (conIP && (ultimo == 0 || millis() - ultimo >= 30000)) {
    ultimo = millis();
    descargar();
  }
}
