// Solución del ejercicio 40.11: el servidor de órdenes del proyecto
// 40a atiende hasta MAX_CLIENTES conexiones TCP a la vez. Cada una
// guarda su línea a medias, porque los bytes llegan a trozos.
#include <Arduino.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr uint16_t PUERTO_TCP = 3333;
constexpr uint16_t PUERTO_ANUNCIO = 3334;
constexpr uint16_t PUERTO_GRUPO = 3335;
const IPAddress GRUPO(239, 10, 0, 1);
constexpr uint32_t PERIODO_ANUNCIO_MS = 2000;
constexpr int PIN_LED = 2;   // LED de usuario en muchas placas ESP32

constexpr int MAX_CLIENTES = 4;
WiFiServer servidor(PUERTO_TCP);
WiFiClient clientes[MAX_CLIENTES];
String lineas[MAX_CLIENTES];
WiFiUDP anuncio, grupo;
char nombre[16];
bool led = false;

// Atiende una orden y devuelve la respuesta (sin salto de línea).
String atender(String orden) {
  orden.trim();
  orden.toUpperCase();
  if (orden == "HOLA") return String("HOLA ") + nombre;
  if (orden == "LED 1" || orden == "LED 0") {
    led = orden.endsWith("1");
    digitalWrite(PIN_LED, led);
    return String("OK LED ") + (led ? 1 : 0);
  }
  if (orden == "ESTADO") {
    char r[64];
    snprintf(r, sizeof r, "t_ms=%lu rssi=%d led=%d", millis(),
             WiFi.RSSI(), led ? 1 : 0);
    return r;
  }
  return "ERROR orden";
}

void servirTCP() {
  WiFiClient nuevo = servidor.accept();
  if (nuevo) {
    int libre = -1;
    for (int i = 0; i < MAX_CLIENTES; i++) {
      if (!clientes[i].connected()) libre = i;
    }
    if (libre < 0) {
      nuevo.print("ERROR lleno\n");      // no cabe: se le avisa
      nuevo.stop();
    } else {
      clientes[libre] = nuevo;
      clientes[libre].setNoDelay(true);
      lineas[libre] = "";
    }
  }
  for (int i = 0; i < MAX_CLIENTES; i++) {
    WiFiClient& c = clientes[i];
    while (c.connected() && c.available()) {
      char ch = c.read();
      if (ch != '\n') {
        if (lineas[i].length() < 64) lineas[i] += ch;
        continue;
      }
      if (lineas[i].startsWith("ADIOS")) {
        c.stop();
        break;
      }
      c.print(atender(lineas[i]) + "\n");
      lineas[i] = "";
    }
  }
}

void anunciar() {
  static uint32_t ultimo = 0;
  if (millis() - ultimo < PERIODO_ANUNCIO_MS) return;
  ultimo = millis();
  anuncio.beginPacket(IPAddress(255, 255, 255, 255), PUERTO_ANUNCIO);
  anuncio.printf("ESP32 %s %s %u", nombre,
                 WiFi.localIP().toString().c_str(), PUERTO_TCP);
  anuncio.endPacket();
}

void responderGrupo() {
  int n = grupo.parsePacket();
  if (n <= 0) return;
  char buf[32] = {0};
  grupo.read(buf, sizeof buf - 1);
  if (strncmp(buf, "QUIEN", 5) != 0) return;
  // Respuesta unicast al que preguntó, a su IP y puerto de origen.
  grupo.beginPacket(grupo.remoteIP(), grupo.remotePort());
  grupo.printf("AQUI %s %s", nombre,
               WiFi.localIP().toString().c_str());
  grupo.endPacket();
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  pinMode(PIN_LED, OUTPUT);
  snprintf(nombre, sizeof nombre, "placa-%04X",
           (uint16_t)(ESP.getEfuseMac() >> 32));
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  Serial.print("conectando");
  uint32_t t0 = millis();
  while (!WiFi.isConnected() && millis() - t0 < 20000) {
    delay(100);                        // solo durante el arranque
  }
  Serial.printf("\n%s en %s\n", nombre,
                WiFi.localIP().toString().c_str());
  servidor.begin();
  anuncio.begin(PUERTO_ANUNCIO);
  grupo.beginMulticast(GRUPO, PUERTO_GRUPO);  // IGMP: unirse
}

void loop() {
  if (!WiFi.isConnected()) return;
  servirTCP();
  anunciar();
  responderGrupo();
}
