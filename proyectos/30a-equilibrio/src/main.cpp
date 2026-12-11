// Capítulo 30, proyecto 30a — Robot de equilibrio (péndulo invertido
// sobre dos ruedas). El lazo de 500 Hz vive en robot.h, fijado al
// núcleo 1 (ESP32 y S3); aquí, en el núcleo 0, van las órdenes y la
// telemetría por serie. Órdenes (una por línea):
//   kpa 80  kda 10  kpv 0.8  kiv 0.8   ganancias de la cascada
//   lqr 1        usa el LQR en lugar de la cascada (lqr 0, al revés)
//   v 0.2   w 1  velocidad (m/s) y giro (rad/s) pedidos
//   tau 0.5      constante del filtro complementario (s)
// Telemetría: «ms,th_grados,thref_grados,v,u,calculo_us» a 50 Hz.
#include "robot.h"

void orden(String l) {
  l.trim();
  const int esp = l.indexOf(' ');
  if (esp < 0) return;
  const String c = l.substring(0, esp);
  const float x = l.substring(esp + 1).toFloat();
  portENTER_CRITICAL(&cerrojo);
  if (c == "kpa") mando.g.kpA = x;
  else if (c == "kda") mando.g.kdA = x;
  else if (c == "kpv") mando.g.kpV = x;
  else if (c == "kiv") mando.g.kiV = x;
  else if (c == "lqr") mando.g.lqr = x != 0;
  else if (c == "v") mando.vRef = x;
  else if (c == "w") mando.wRef = x;
  else if (c == "tau") mando.tau = x;
  portEXIT_CRITICAL(&cerrojo);
}

void comunicaciones(void*) {
  String linea;
  Muestra s;
  for (;;) {
    while (Serial.available()) {
      const char ch = Serial.read();
      if (ch == '\n') { orden(linea); linea = ""; } else linea += ch;
    }
    while (xQueueReceive(colaTel, &s, pdMS_TO_TICKS(10)) == pdTRUE) {
      Serial.printf("%lu,%.2f,%.2f,%.3f,%.2f,%u\n",
                    (unsigned long)s.ms, s.th * RAD_TO_DEG,
                    s.thRef * RAD_TO_DEG, s.v, s.u, s.calculoUs);
    }
  }
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  iniciarHardware();
  xTaskCreatePinnedToCore(comunicaciones, "com", 4096, nullptr, 5,
                          nullptr, 0);
  arrancarLazo();
  Serial.printf("# lazo de 500 Hz en el núcleo %d\n", (int)NUCLEO_LAZO);
}

void loop() { vTaskDelete(nullptr); }
