// Capítulo 69, proyecto 69a — Captura de gestos para entrenar.
// Con la orden «g» por el puerto serie cuenta 3-2-1, graba 64 muestras
// de la IMU a 50 Hz (1,28 s) y las envía en un bloque:
//   VENTANA 64 6 / 64 líneas «ax,ay,az,gx,gy,gz» / FIN
// python -m tinyml.capturar recoge los bloques y los etiqueta.
#include <Arduino.h>
#include "imu.h"

float ventana[MUESTRAS][6];

void grabar() {
  for (int s = 3; s > 0; s--) {  // cuenta atrás para el gesto
    Serial.printf("# %d…\n", s);
    delay(500);
  }
  Serial.println("# ¡ya!");
  uint32_t siguiente = micros();
  for (int k = 0; k < MUESTRAS; k++) {
    while (int32_t(micros() - siguiente) < 0) {
    }  // espera activa: 50 Hz exactos
    siguiente += PERIODO_US;
    leerIMU(ventana[k]);
  }
  Serial.printf("VENTANA %d 6\n", MUESTRAS);
  for (auto& f : ventana)
    Serial.printf("%.4f,%.4f,%.4f,%.2f,%.2f,%.2f\n", f[0], f[1], f[2],
                  f[3], f[4], f[5]);
  Serial.println("FIN");
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  if (!iniciarIMU()) {
    Serial.println("# MPU6050: no contesta en 0x68");
    while (true) delay(1000);
  }
  Serial.println("# Listo: envía «g» para grabar un gesto");
}

void loop() {
  if (Serial.available() && Serial.read() == 'g') grabar();
}
