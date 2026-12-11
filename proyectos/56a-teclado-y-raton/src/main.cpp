// Capítulo 56a — Teclado y ratón USB con TinyUSB (S2 y S3).
// El joystick mueve el puntero, su pulsador hace clic y el botón B1
// escribe una línea con la distribución española. BOOT activa y
// desactiva el ratón: un puntero desbocado se para con un dedo.
// Serial sigue en la UART0 (conector «UART»); el USB OTG va por
// GPIO19 (D−) y GPIO20 (D+), el conector «USB».
#include <Arduino.h>
#include "USB.h"
#include "USBHIDKeyboard.h"
#include "USBHIDMouse.h"

constexpr int PIN_JOY_X = 1;     // ADC1: eje horizontal del joystick
constexpr int PIN_JOY_Y = 2;     // ADC1: eje vertical
constexpr int PIN_JOY_SW = 4;    // pulsador del joystick, a GND
constexpr int PIN_B1 = 5;        // botón B1, a GND
constexpr int PIN_BOOT = 0;      // botón BOOT de la placa

constexpr int ZONA_MUERTA = 300;   // cuentas de ADC alrededor del 0
constexpr int VEL_MAX = 12;        // píxeles por informe, como mucho
constexpr uint32_t PERIODO_MS = 10;  // un informe cada 10 ms

USBHIDKeyboard teclado;
USBHIDMouse raton;
int centroX = 2048, centroY = 2048;  // se miden al arrancar
bool ratonActivo = true;

// Cuentas del ADC (0..4095) -> desplazamiento con signo.
int8_t eje(int lectura, int centro) {
  int d = lectura - centro;
  if (abs(d) < ZONA_MUERTA) return 0;
  d += d > 0 ? -ZONA_MUERTA : ZONA_MUERTA;
  return constrain(d * VEL_MAX / (2048 - ZONA_MUERTA),
                   -VEL_MAX, VEL_MAX);
}

// Flanco de bajada con antirrebote de 30 ms (capítulo de GPIO).
bool pulsado(int pin, bool &anterior, uint32_t &t) {
  bool ahora = digitalRead(pin) == LOW;
  bool flanco = ahora && !anterior && millis() - t > 30;
  if (ahora != anterior) t = millis();
  anterior = ahora;
  return flanco;
}

void setup() {
  Serial.begin(115200);
  for (int p : {PIN_JOY_SW, PIN_B1, PIN_BOOT}) pinMode(p, INPUT_PULLUP);
  analogReadResolution(12);
  centroX = analogRead(PIN_JOY_X);   // joystick en reposo al encender
  centroY = analogRead(PIN_JOY_Y);
  teclado.begin(KeyboardLayout_es_ES);  // códigos de la tecla española
  raton.begin();
  USB.manufacturerName("Fabrica de Agentes");
  USB.productName("Teclado y raton 56a");
  USB.begin();                     // enumera: aparecen los dispositivos
  Serial.printf("56a: centro %d, %d; BOOT activa o para el raton\n",
                centroX, centroY);
}

void loop() {
  static bool antSW = false, antB1 = false, antBOOT = false;
  static uint32_t tSW = 0, tB1 = 0, tBOOT = 0, tInforme = 0;
  if (pulsado(PIN_BOOT, antBOOT, tBOOT)) {
    ratonActivo = !ratonActivo;
    Serial.printf("raton %s\n", ratonActivo ? "activo" : "parado");
  }
  if (pulsado(PIN_B1, antB1, tB1)) {
    teclado.println("Hola desde el ESP32: 56a");  // solo ASCII
    Serial.println("B1: linea escrita");
  }
  if (ratonActivo && pulsado(PIN_JOY_SW, antSW, tSW)) raton.click();
  if (ratonActivo && millis() - tInforme >= PERIODO_MS) {
    tInforme = millis();
    int8_t dx = eje(analogRead(PIN_JOY_X), centroX);
    int8_t dy = eje(analogRead(PIN_JOY_Y), centroY);
    if (dx || dy) raton.move(dx, dy);   // informe relativo
  }
}
