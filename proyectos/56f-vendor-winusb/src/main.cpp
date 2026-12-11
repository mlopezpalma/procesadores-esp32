// Capítulo 56f — Clase vendor (0xFF) con WinUSB sin Zadig.
// Una interfaz del fabricante con dos endpoints bulk (eco) y tres
// peticiones de control propias. Para que Windows cargue WinUSB él
// solo, el dispositivo declara USB 2.1, el BOS del núcleo anuncia
// un conjunto «Microsoft OS 2.0» de 0xB2 bytes con el código 0x02,
// y esta placa lo construye y lo entrega cuando Windows lo pide.
// Fuentes: Microsoft OS 2.0 Descriptors Specification; BOS y código
// en cores/esp32/esp32-hal-tinyusb.c (núcleo 3.3.13).
#include <Arduino.h>
#include "USB.h"
#include "USBVendor.h"

constexpr uint8_t COD_MS = 0x02;       // código del BOS del núcleo
constexpr uint16_t LARGO_MSOS = 0xB2;  // el BOS anuncia 178 bytes
constexpr uint16_t IDX_MSOS = 7;       // wIndex: MS_OS_20_DESCRIPTOR
constexpr uint8_t PET_LED = 0x10;      // OUT, wValue = 0 o 1
constexpr uint8_t PET_ESTADO = 0x11;   // IN, 8 bytes
constexpr uint8_t PET_REINICIA = 0x12; // OUT, pone a 0 la cuenta
const char GUID[] = "{37415076-49AB-4F0D-B93F-4C4E9D39987A}";

USBVendor vendor(64);             // endpoints bulk de 64 B
uint8_t msos[LARGO_MSOS];
volatile uint32_t recibidos = 0;  // bytes llegados por bulk OUT
bool led = false;

// Escritores little-endian sobre msos[]; devuelven la posición.
size_t pon16(size_t i, uint16_t v) {
  msos[i] = v & 0xFF;
  msos[i + 1] = v >> 8;
  return i + 2;
}
size_t pon32(size_t i, uint32_t v) {
  return pon16(pon16(i, v & 0xFFFF), v >> 16);
}
size_t ponUtf16(size_t i, const char *s) {   // con el 0 final
  do { i = pon16(i, (uint8_t)*s); } while (*s++);
  return i;
}

void construirMsos() {
  size_t i = 0;
  // cabecera del conjunto: largo, tipo 0, Windows 8.1, largo total
  i = pon16(i, 10); i = pon16(i, 0x00);
  i = pon32(i, 0x06030000); i = pon16(i, LARGO_MSOS);
  // subconjunto de la configuración 0 (tipo 1)
  i = pon16(i, 8); i = pon16(i, 0x01); msos[i++] = 0; msos[i++] = 0;
  i = pon16(i, LARGO_MSOS - 10);
  // subconjunto de la función que empieza en la interfaz 0 (tipo 2)
  i = pon16(i, 8); i = pon16(i, 0x02); msos[i++] = 0; msos[i++] = 0;
  i = pon16(i, LARGO_MSOS - 18);
  // ID compatible (tipo 3): «WINUSB» y 8 bytes de subID a 0
  i = pon16(i, 20); i = pon16(i, 0x03);
  memset(msos + i, 0, 16); memcpy(msos + i, "WINUSB", 6); i += 16;
  // propiedad del registro (tipo 4): DeviceInterfaceGUIDs, multicadena
  i = pon16(i, LARGO_MSOS - i); i = pon16(i, 0x04);
  i = pon16(i, 7);                // REG_MULTI_SZ
  i = pon16(i, 42);               // 21 caracteres UTF-16 con el 0
  i = ponUtf16(i, "DeviceInterfaceGUIDs");
  i = pon16(i, 80);               // 38 + 0 + 0 final: 40 caracteres
  i = ponUtf16(i, GUID);
  i = pon16(i, 0);                // segundo 0: fin de la multicadena
  if (i != LARGO_MSOS) Serial.printf("MSOS mal: %u B\n", (unsigned)i);
}

// Peticiones de control del fabricante. Se contesta en la etapa
// SETUP; en las demás basta con decir que sí. false = STALL.
bool alPedir(uint8_t puerto, uint8_t etapa,
             arduino_usb_control_request_t const *p) {
  if (p->bmRequestType != REQUEST_TYPE_VENDOR) return false;
  if (etapa != REQUEST_STAGE_SETUP) return true;
  bool entrada = p->bmRequestDirection == REQUEST_DIRECTION_IN;
  if (p->bRequest == COD_MS && p->wIndex == IDX_MSOS && entrada) {
    return vendor.sendResponse(puerto, p, msos, LARGO_MSOS);
  }
  if (p->bRequest == PET_LED && !entrada) {
    led = p->wValue != 0;
    rgbLedWrite(RGB_BUILTIN, 0, led ? 40 : 0, 0);   // verde
    return vendor.sendResponse(puerto, p);           // sin datos
  }
  if (p->bRequest == PET_ESTADO && entrada) {
    static uint32_t estado[2];    // debe seguir vivo tras volver
    estado[0] = millis();
    estado[1] = recibidos;
    return vendor.sendResponse(puerto, p, estado, sizeof estado);
  }
  if (p->bRequest == PET_REINICIA && !entrada) {
    recibidos = 0;
    return vendor.sendResponse(puerto, p);
  }
  return false;                   // petición desconocida: STALL
}

// Datos por bulk OUT: se cuentan y se devuelven por bulk IN (eco).
void alEvento(void *, esp_event_base_t, int32_t id, void *datos) {
  if (id != ARDUINO_USB_VENDOR_DATA_EVENT) return;
  uint8_t buf[64];
  size_t n = vendor.read(buf, sizeof buf);
  while (n > 0) {
    recibidos += n;
    vendor.write(buf, n);
    n = vendor.read(buf, sizeof buf);
  }
}

void setup() {
  Serial.begin(115200);
  construirMsos();
  vendor.onRequest(alPedir);
  vendor.onEvent(alEvento);
  vendor.begin();
  USB.usbVersion(0x0210);         // 2.1: Windows pide el BOS
  USB.firmwareVersion(0x0100);    // cámbialo si Windows no relee
  USB.manufacturerName("Fabrica de Agentes");
  USB.productName("Vendor 56f");
  USB.begin();
  Serial.printf("56f: interfaz vendor; GUID %s\n", GUID);
}

void loop() {
  static uint32_t t = 0;
  if (millis() - t > 5000) {
    t = millis();
    Serial.printf("montado=%d recibidos=%lu led=%d\n",
                  vendor.mounted(), (unsigned long)recibidos, led);
  }
  delay(10);
}
