// Capítulo 56c — Puerto serie CDC de TinyUSB y medida del caudal.
// El conector «USB» es un puerto CDC-ACM propio (cdc); Serial sigue
// en la UART0 y cuenta lo que pasa en el USB: baudios que pide el
// PC, DTR y RTS, desbordamientos. Órdenes por el puerto CDC:
//   INFO       una línea con el estado
//   ENVIA n    la placa envía n bytes (k & 0xFF) lo más rápido que
//              puede; el PC mide el caudal (usbdisp/caudal_cdc.py)
//   RECIBE n   la placa cuenta n bytes y contesta «OK n t_us»
#include <Arduino.h>
#include "USB.h"
#include "USBCDC.h"

USBCDC cdc;                       // interfaz CDC 0 de TinyUSB
volatile uint32_t baudiosPedidos = 0;
volatile bool dtr = false;

// Eventos del CDC: llegan en la tarea de eventos del USB.
void alEvento(void *, esp_event_base_t base, int32_t id, void *datos) {
  auto *d = (arduino_usb_cdc_event_data_t *)datos;
  if (id == ARDUINO_USB_CDC_LINE_CODING_EVENT) {
    baudiosPedidos = d->line_coding.bit_rate;   // no cambia nada
    Serial.printf("PC pide %lu baudios (sin efecto en USB)\n",
                  (unsigned long)baudiosPedidos);
  } else if (id == ARDUINO_USB_CDC_LINE_STATE_EVENT) {
    dtr = d->line_state.dtr;
    Serial.printf("DTR=%d RTS=%d\n", d->line_state.dtr,
                  d->line_state.rts);
  } else if (id == ARDUINO_USB_CDC_RX_OVERFLOW_EVENT) {
    Serial.printf("RX desbordado: %u bytes perdidos\n",
                  (unsigned)d->rx_overflow.dropped_bytes);
  }
}

void enviar(uint32_t n) {
  uint8_t bloque[512];
  uint32_t k = 0, t0 = micros();
  while (k < n) {
    uint32_t m = min<uint32_t>(sizeof bloque, n - k);
    for (uint32_t i = 0; i < m; i++) bloque[i] = (k + i) & 0xFF;
    k += cdc.write(bloque, m);    // bloquea si el búfer está lleno
  }
  cdc.flush();
  Serial.printf("ENVIA %lu: %lu us en la placa\n", (unsigned long)n,
                (unsigned long)(micros() - t0));
}

void recibir(uint32_t n) {
  uint8_t bloque[512];
  uint32_t k = 0, t0 = 0;
  while (k < n) {
    int m = cdc.read(bloque, min<uint32_t>(sizeof bloque, n - k));
    if (m > 0 && k == 0) t0 = micros();   // desde el primer byte
    if (m > 0) k += m;
    else delay(1);
  }
  cdc.printf("OK %lu %lu\n", (unsigned long)n,
             (unsigned long)(micros() - t0));
}

void setup() {
  Serial.begin(115200);
  cdc.onEvent(alEvento);
  cdc.setRxBufferSize(4096);      // margen para ráfagas del PC
  cdc.begin();
  USB.manufacturerName("Fabrica de Agentes");
  USB.productName("CDC 56c");
  USB.begin();
  Serial.println("56c: puerto CDC listo en el conector USB");
}

void loop() {
  static String linea;
  while (cdc.available()) {
    char c = cdc.read();
    if (c != '\n') { linea += c; continue; }
    linea.trim();
    if (linea == "INFO") {
      cdc.printf("56c baudios=%lu dtr=%d\n",
                 (unsigned long)baudiosPedidos, dtr);
    } else if (linea.startsWith("ENVIA ")) {
      enviar(linea.substring(6).toInt());
    } else if (linea.startsWith("RECIBE ")) {
      recibir(linea.substring(7).toInt());
    } else {
      cdc.println("ERROR orden");
    }
    linea = "";
  }
}
