// Capítulo 72d — p26 corregido. Las líneas «CORREGIDO» son los
// cambios respecto a ia-original/main.cpp, el código de la IA.
// Dispositivo USB compuesto en ESP32-S3: un mando HID con dos ejes y 4
// botones, mas un puerto CDC que acepta la orden "ESTADO".
// USB OTG en GPIO19/20 (conector "USB"); Serial queda en la UART0.
//
// Lo que vera el PC:
// - Windows: un controlador de juego en joy.cpl (Panel de control >
//   Dispositivos de juego), con 2 ejes y 4 botones.
// - Linux: /dev/input/jsN; se comprueba con jstest /dev/input/jsN.
// - El puerto CDC aparece como /dev/ttyACMN (Linux) o COMn (Windows).

#include <Arduino.h>
#include <USB.h>
#include <USBHIDGamepad.h>
#include <USBCDC.h>

constexpr int PIN_EJE_X = 1;   // ADC1
constexpr int PIN_EJE_Y = 2;   // ADC1
constexpr int PIN_BOTON[4] = {4, 5, 6, 7};
constexpr int ZONA_MUERTA = 200;
constexpr uint32_t PERIODO_MUESTREO_MS = 5;

USBHIDGamepad mando;
USBCDC cdc;

int16_t ultimo_x = 0, ultimo_y = 0;
uint8_t ultimos_botones = 0;
uint32_t ultimo_ms = 0;

// Convierte una lectura de 12 bits (0..4095) en -127..127, con
// zona muerta.
int8_t escalar(int crudo) {
  int centrado = crudo - 2048;
  if (abs(centrado) < ZONA_MUERTA) return 0;
  int v = (centrado > 0) ? centrado - ZONA_MUERTA
                         : centrado + ZONA_MUERTA;
  v = v * 127 / (2048 - ZONA_MUERTA);
  return (int8_t)constrain(v, -127, 127);
}

// Lee el estado actual y envia un informe solo si algo ha cambiado.
void muestrear() {
  int8_t x = escalar(analogRead(PIN_EJE_X));
  int8_t y = escalar(analogRead(PIN_EJE_Y));

  uint8_t botones = 0;
  for (int i = 0; i < 4; i++) {
    if (digitalRead(PIN_BOTON[i]) == LOW) botones |= (1 << i);
  }

  if (x != ultimo_x || y != ultimo_y || botones != ultimos_botones) {
    ultimo_x = x;
    ultimo_y = y;
    ultimos_botones = botones;
    // CORREGIDO: send() pide los 6 ejes, el «hat» y 32 botones
    // (USBHIDGamepad.h del núcleo 3.3.13); los que no hay, a 0.
    mando.send(x, y, 0, 0, 0, 0, HAT_CENTER, botones);
  }
}

// Atiende la orden "ESTADO" del puerto CDC.
// CORREGIDO (no lo ve el compilador): readStringUntil() espera hasta
// 1 s si la línea llega a medias y el mando deja de muestrearse;
// se junta la línea carácter a carácter, sin esperar.
void atender_cdc() {
  static String orden;
  while (cdc.available()) {
    char c = cdc.read();
    if (c != '\n') {
      if (c != '\r' && orden.length() < 16) orden += c;
      continue;
    }
    if (orden == "ESTADO") {
      char linea[64];
      snprintf(linea, sizeof(linea), "x=%d y=%d botones=%02X\n",
               ultimo_x, ultimo_y, ultimos_botones);
      cdc.print(linea);
    }
    orden = "";
  }
}

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);
  for (int i = 0; i < 4; i++) pinMode(PIN_BOTON[i], INPUT_PULLUP);

  cdc.begin();
  mando.begin();
  USB.begin();
}

void loop() {
  if (millis() - ultimo_ms >= PERIODO_MUESTREO_MS) {
    ultimo_ms = millis();
    muestrear();
  }
  atender_cdc();
}
