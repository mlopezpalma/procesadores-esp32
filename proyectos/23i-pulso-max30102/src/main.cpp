// Capítulo 23, proyecto i — Pulso con el MAX30102.
// El LED infrarrojo ilumina el dedo y el fotodiodo recoge la luz
// que vuelve. Cada latido llena de sangre los capilares, que
// absorben más: la señal baja un poco. El programa quita la
// componente continua con un filtro paso alto, detecta los cruces
// por cero hacia abajo y calcula las pulsaciones por minuto con la
// media de los últimos intervalos. No es un aparato médico.
#include <Arduino.h>
#include <MAX30105.h>        // la biblioteca sirve para el MAX30102
#include <Wire.h>
#include "pines_i2c.h"

constexpr uint32_t MIN_DEDO = 50000;  // IR por debajo: no hay dedo
constexpr int N_MEDIA = 4;            // intervalos promediados
MAX30105 sensor;
float continua = 0, anterior = 0;
uint32_t tUltimo = 0;
float intervalos[N_MEDIA];
int nInt = 0;

void setup() {
  Serial.begin(115200);
  delay(1500);
  Wire.begin(PIN_SDA, PIN_SCL, 400000);
  if (!sensor.begin(Wire, I2C_SPEED_FAST)) {   // dirección 0x57
    Serial.println("MAX30102 no encontrado");
    while (true) delay(1000);
  }
  // LED a 0x1F (≈ 6,2 mA: 0,2 mA por paso), media de 4 muestras,
  // modo rojo + IR, 100 muestras/s (25/s en la FIFO tras la media),
  // pulso de 411 µs (18 bits) y fondo de escala de 4096 nA.
  sensor.setup(0x1F, 4, 2, 100, 411, 4096);
}

void loop() {
  sensor.check();                       // vacía la FIFO del sensor
  while (sensor.available()) {
    uint32_t ir = sensor.getFIFOIR();
    sensor.nextSample();
    if (ir < MIN_DEDO) {                // sin dedo: reinicia
      nInt = 0;
      continua = ir;
      continue;
    }
    continua += 0.05f * (ir - continua);  // media móvil exponencial
    float ac = ir - continua;             // solo la parte pulsátil
    // Cruce por cero hacia abajo = un latido
    if (anterior >= 0 && ac < 0) {
      uint32_t ahora = millis();
      float dt = (ahora - tUltimo) / 1000.0f;
      tUltimo = ahora;
      if (dt > 0.3f && dt < 2.0f) {     // 30-200 pulsaciones/min
        intervalos[nInt % N_MEDIA] = dt;
        nInt++;
      }
      if (nInt >= N_MEDIA) {
        float suma = 0;
        for (float x : intervalos) suma += x;
        Serial.printf("Pulso: %.0f /min  (IR %lu)\n",
                      60.0f * N_MEDIA / suma, ir);
      }
    }
    anterior = ac;
  }
}
