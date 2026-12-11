// Capítulo 17, proyecto b — Eventos del USB-Serial/JTAG (S3, C3, C6
// y H2). Serial es el puerto CDC del USB integrado; Serial0 es la
// UART0, que sale por el conversor USB-serie de la placa. El programa
// apunta en Serial0 cada evento del USB: reinicio del bus, terminal
// abierto o cerrado (DTR) y datos recibidos, y hace eco de lo que
// llega. Así ves qué pasa en el cable mientras el PC abre y cierra
// el puerto, o mientras desenchufas y vuelves a enchufar.
#include <Arduino.h>

#if !ARDUINO_USB_CDC_ON_BOOT || !ARDUINO_USB_MODE
#error "Compila con ARDUINO_USB_CDC_ON_BOOT=1 y ARDUINO_USB_MODE=1"
#endif

static volatile uint32_t reinicios = 0, conexiones = 0;

// Se ejecuta en la tarea de eventos, no en una interrupción
static void alEvento(void *, esp_event_base_t base, int32_t id,
                     void *) {
  if (base != ARDUINO_HW_CDC_EVENTS) return;
  switch (id) {
    case ARDUINO_HW_CDC_BUS_RESET_EVENT:
      reinicios++;
      Serial0.println("USB: reinicio del bus (host enumera)");
      break;
    case ARDUINO_HW_CDC_CONNECTED_EVENT:
      conexiones++;
      Serial0.println("USB: terminal abierto en el PC");
      break;
    case ARDUINO_HW_CDC_DISCONNECTED_EVENT:
      Serial0.println("USB: terminal cerrado o cable fuera");
      break;
    case ARDUINO_HW_CDC_RX_EVENT:
      Serial0.printf("USB: %d bytes recibidos\n", Serial.available());
      break;
    default:
      break;
  }
}

void setup() {
  Serial0.begin(115200);             // UART0: registro de eventos
  Serial.onEvent(alEvento);
  Serial.begin();                    // CDC: la velocidad no importa
  Serial0.println("\nEventos del USB-Serial/JTAG; registro en UART0");
}

void loop() {
  static uint32_t ultimo = 0;
  while (Serial.available()) {       // eco en mayúsculas
    Serial.write(toupper(Serial.read()));
  }
  if (millis() - ultimo >= 3000) {
    ultimo = millis();
    Serial0.printf("estado: cable %s, terminal %s, %lu reinicios, "
                   "%lu conexiones\n",
                   HWCDC::isPlugged() ? "sí" : "no",
                   Serial ? "abierto" : "cerrado",
                   (unsigned long)reinicios,
                   (unsigned long)conexiones);
    if (Serial) Serial.printf("hola desde %s\n", ESP.getChipModel());
  }
}
