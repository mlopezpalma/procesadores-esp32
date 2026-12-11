// Capítulo 32, proyecto 32b — Puente UDP hacia un nodo ROS 2 del PC.
// Manda al PC (puerto 8888) líneas de texto:
//   o T X Y TH V W            odometría a 20 Hz (ms, m, rad, m/s, rad/s)
//   i T AX AY AZ GX GY GZ     IMU a 50 Hz (m/s², rad/s)
// y escucha en el puerto 8889 la orden «c V W» (cmd_vel).
// Como en 32a, sin robot la pose se simula integrando la orden.
#include <Arduino.h>
#include <WiFi.h>
#include <WiFiUdp.h>
#include "cinematica.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr uint16_t PUERTO_PC = 8888, PUERTO_PLACA = 8889;
constexpr uint32_t ODOM_MS = 50, IMU_MS = 20;
constexpr uint32_t ORDEN_CADUCA_MS = 500;
constexpr float G = 9.81f;

WiFiUDP udp;
IPAddress pc(PC_IP[0], PC_IP[1], PC_IP[2], PC_IP[3]);
Diferencial robot;
Pose pose;
float vOrden = 0, wOrden = 0;
uint32_t tOrden = 0;

void enviar(const char* linea) {
  udp.beginPacket(pc, PUERTO_PC);
  udp.write(reinterpret_cast<const uint8_t*>(linea), strlen(linea));
  udp.endPacket();
}

void setup() {
  Serial.begin(115200);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  Serial.print("# conectando");
  while (WiFi.status() != WL_CONNECTED) {  // solo al arrancar
    delay(250);
    Serial.print('.');
  }
  Serial.printf("\n# IP de la placa: %s\n",
                WiFi.localIP().toString().c_str());
  udp.begin(PUERTO_PLACA);
}

void loop() {
  static uint32_t tOdom = 0, tImu = 0, tAntes = millis();
  const uint32_t ahora = millis();
  // 1. Órdenes del PC: «c V W»
  char buf[64];
  while (udp.parsePacket() > 0) {
    const int n = udp.read(buf, sizeof(buf) - 1);
    buf[n > 0 ? n : 0] = '\0';
    float v, w;
    if (sscanf(buf, "c %f %f", &v, &w) == 2) {
      vOrden = v;
      wOrden = w;
      tOrden = ahora;
    }
  }
  // 2. Robot simulado
  const bool valida = ahora - tOrden < ORDEN_CADUCA_MS;
  float v = valida ? vOrden : 0, w = valida ? wOrden : 0;
  limitarRuedas(robot, v, w);
  avanzarPose(pose, v * (ahora - tAntes) * 1e-3f,
              w * (ahora - tAntes) * 1e-3f);
  tAntes = ahora;
  // 3. Telemetría
  char linea[96];
  if (ahora - tOdom >= ODOM_MS) {
    tOdom = ahora;
    snprintf(linea, sizeof(linea), "o %lu %.4f %.4f %.4f %.3f %.3f\n",
             (unsigned long)ahora, pose.x, pose.y, pose.th, v, w);
    enviar(linea);
  }
  if (ahora - tImu >= IMU_MS) {
    tImu = ahora;
    snprintf(linea, sizeof(linea), "i %lu 0 %.3f %.3f 0 0 %.3f\n",
             (unsigned long)ahora, v * w, G, w);
    enviar(linea);
  }
}
