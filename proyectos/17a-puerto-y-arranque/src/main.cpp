// Capítulo 17, proyecto a — Cómo arrancó la placa y por qué puerto
// habla Serial. Imprime el chip, la causa del último reinicio, cuántas
// veces ha arrancado desde que recibió alimentación y a qué periférico
// está unido Serial: la UART0 (conversor USB-serie externo), el
// USB-Serial/JTAG integrado o el USB OTG con TinyUSB. Se compila con
// ARDUINO_USB_CDC_ON_BOOT=0 y =1 (entornos -cdc) para comparar.
#include <Arduino.h>
#include <esp_system.h>

// Sobrevive a los reinicios por software, no a un corte de corriente
RTC_NOINIT_ATTR static uint32_t arranques;
RTC_NOINIT_ATTR static uint32_t marca;
constexpr uint32_t MARCA_VALIDA = 0xC0FFEE17;

static const char *causa(esp_reset_reason_t r) {
  switch (r) {
    case ESP_RST_POWERON:   return "encendido (power-on)";
    case ESP_RST_EXT:       return "pin EN externo";
    case ESP_RST_SW:        return "esp_restart() por software";
    case ESP_RST_PANIC:     return "excepción (panic)";
    case ESP_RST_INT_WDT:   return "watchdog de interrupciones";
    case ESP_RST_TASK_WDT:  return "watchdog de tareas";
    case ESP_RST_WDT:       return "otro watchdog (p. ej. RTC)";
    case ESP_RST_DEEPSLEEP: return "salida de deep sleep";
    case ESP_RST_BROWNOUT:  return "caída de tensión (brownout)";
    case ESP_RST_USB:       return "periférico USB (p. ej. esptool)";
    case ESP_RST_JTAG:      return "JTAG";
    default:                return "desconocida";
  }
}

// Qué es Serial en este programa: lo decide el preprocesador
static const char *puertoSerial() {
#if ARDUINO_USB_CDC_ON_BOOT && ARDUINO_USB_MODE
  return "USB-Serial/JTAG integrado (HWCDC, clase CDC-ACM)";
#elif ARDUINO_USB_CDC_ON_BOOT
  return "USB OTG con TinyUSB (USBCDC, clase CDC-ACM)";
#else
  return "UART0 (pines TX0/RX0 y conversor USB-serie)";
#endif
}

static void informe() {
  Serial.println();
  Serial.printf("Chip: %s rev. %d, núcleo Arduino %s, ESP-IDF %s\n",
                ESP.getChipModel(), ESP.getChipRevision(),
                ESP_ARDUINO_VERSION_STR, esp_get_idf_version());
  Serial.printf("Causa del reinicio: %s\n", causa(esp_reset_reason()));
  Serial.printf("Arranques desde el encendido: %lu\n",
                (unsigned long)arranques);
  Serial.printf("Serial es: %s\n", puertoSerial());
  Serial.printf("ARDUINO_USB_CDC_ON_BOOT=%d\n",
                ARDUINO_USB_CDC_ON_BOOT);
#if SOC_USB_SERIAL_JTAG_SUPPORTED
  // El host envía una trama SOF cada 1 ms si hay cable de datos
  Serial.printf("USB-Serial/JTAG: cable %s, terminal %s\n",
                HWCDC::isPlugged() ? "enchufado" : "sin enchufar",
                HWCDC::isConnected() ? "abierto" : "cerrado");
#endif
}

void setup() {
  if (esp_reset_reason() == ESP_RST_POWERON || marca != MARCA_VALIDA) {
    arranques = 0;           // la RTC acaba de recibir tensión
    marca = MARCA_VALIDA;
  }
  arranques++;
  Serial.begin(115200);
  // Con USB CDC, espera hasta 3 s a que el PC abra el puerto
  const uint32_t t0 = millis();
  while (!Serial && millis() - t0 < 3000) delay(10);
  informe();
  Serial.println("Escribe r + Intro para reiniciar con esp_restart()");
}

void loop() {
  static uint32_t ultimo = 0;
  if (Serial.available() && Serial.read() == 'r') {
    Serial.println("Reiniciando...");
    Serial.flush();
    esp_restart();
  }
  if (millis() - ultimo >= 5000) {
    ultimo = millis();
    Serial.printf("[%lu s] sigo vivo por %s\n",
                  (unsigned long)(millis() / 1000), puertoSerial());
  }
}
