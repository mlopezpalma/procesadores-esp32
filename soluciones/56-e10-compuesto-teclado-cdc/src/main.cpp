// Solución 56.10 — Dispositivo compuesto: teclado HID y puerto CDC.
// Lo que se escribe en el puerto CDC (una línea) lo «teclea» la
// placa en el PC; cada línea tecleada se confirma por el CDC.
// El PC ve un solo dispositivo con tres interfaces: HID, y CDC
// (control y datos). Cada clase solo hay que declararla.
#include <Arduino.h>
#include "USB.h"
#include "USBCDC.h"
#include "USBHIDKeyboard.h"

USBCDC cdc;
USBHIDKeyboard teclado;
constexpr size_t MAX_LINEA = 80;

void setup() {
  Serial.begin(115200);
  teclado.begin(KeyboardLayout_es_ES);
  cdc.begin();
  USB.productName("Compuesto 56.10");
  USB.begin();
}

void loop() {
  static char linea[MAX_LINEA + 1];
  static size_t n = 0;
  while (cdc.available()) {
    char c = cdc.read();
    if (c == '\r') continue;
    if (c != '\n' && n < MAX_LINEA) {
      linea[n++] = c;
      continue;
    }
    linea[n] = 0;
    teclado.println(linea);       // solo ASCII: ver el capítulo
    cdc.printf("tecleado: %u caracteres\n", (unsigned)n);
    n = 0;
  }
}
