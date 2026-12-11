// Capítulo 46d — Teclado y ratón BLE (HID sobre GATT, HOGP) escritos
// directamente con NimBLEHIDDevice de NimBLE-Arduino 2.6.0. Sustituye
// a ESP32-BLE-Keyboard, que no compila con el núcleo 3.x.
// Un solo dispositivo con dos informes (report ID 1 teclado, 2 ratón).
// Órdenes por el monitor serie:
//   t <texto>   escribe el texto (letras, cifras, espacio y punto)
//   m <dx> <dy> mueve el ratón (-127..127)
//   c           clic izquierdo
// El botón BOOT escribe «Hola desde ESP32» y pulsa Intro.
#include <Arduino.h>
#include <NimBLEDevice.h>
#include <NimBLEHIDDevice.h>

#include "mapa_hid.h"

#if CONFIG_IDF_TARGET_ESP32 || CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_BOTON = 0;  // botón BOOT de la placa
#else
constexpr int PIN_BOTON = 9;  // BOOT en C3, C6 y H2
#endif

NimBLEHIDDevice* hid = nullptr;
NimBLECharacteristic *entradaTeclado, *entradaRaton;
bool conectado = false;
String orden;

class AlConectar : public NimBLEServerCallbacks {
  void onConnect(NimBLEServer*, NimBLEConnInfo& info) override {
    Serial.printf("Conectado %s\n",
                  info.getAddress().toString().c_str());
  }
  void onDisconnect(NimBLEServer*, NimBLEConnInfo&, int m) override {
    conectado = false;
    Serial.printf("Desconectado (0x%02x)\n", m & 0xFF);
  }
  void onAuthenticationComplete(NimBLEConnInfo& info) override {
    // El anfitrión solo usa el teclado con el enlace cifrado.
    conectado = info.isEncrypted();
    Serial.printf("Cifrado: %s, vinculado: %s\n",
                  info.isEncrypted() ? "sí" : "no",
                  info.isBonded() ? "sí" : "no");
  }
} alConectar;

// Informe de teclado: modificadores, reservado y 6 teclas a la vez.
void enviarTecla(uint8_t modificador, uint8_t codigo) {
  uint8_t informe[8] = {modificador, 0, codigo, 0, 0, 0, 0, 0};
  entradaTeclado->setValue(informe, sizeof informe);
  entradaTeclado->notify();
  delay(8);  // deja un evento de conexión entre pulsar y soltar
  memset(informe, 0, sizeof informe);  // todas las teclas sueltas
  entradaTeclado->setValue(informe, sizeof informe);
  entradaTeclado->notify();
  delay(8);
}

void escribir(const String& texto) {
  for (char c : texto) {
    uint8_t mod, cod;
    if (asciiAHid(c, mod, cod)) enviarTecla(mod, cod);
  }
}

// Informe de ratón: botones, dx, dy y rueda (con signo).
void moverRaton(int8_t dx, int8_t dy, uint8_t botones = 0) {
  uint8_t informe[4] = {botones, uint8_t(dx), uint8_t(dy), 0};
  entradaRaton->setValue(informe, sizeof informe);
  entradaRaton->notify();
}

void atender(const String& o) {
  if (!conectado) {
    Serial.println("Sin anfitrión emparejado");
    return;
  }
  if (o.startsWith("t ")) {
    escribir(o.substring(2));
  } else if (o.startsWith("m ")) {
    int dx = 0, dy = 0;
    sscanf(o.c_str() + 2, "%d %d", &dx, &dy);
    moverRaton(constrain(dx, -127, 127), constrain(dy, -127, 127));
  } else if (o == "c") {
    moverRaton(0, 0, 0x01);  // botón izquierdo pulsado
    delay(8);
    moverRaton(0, 0, 0x00);  // y suelto
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_BOTON, INPUT_PULLUP);
  NimBLEDevice::init("Fabrica-Teclado");
  // HID exige cifrado: vinculación + Secure Connections, sin passkey
  // (Just Works), porque el ESP32 no tiene pantalla ni teclado.
  NimBLEDevice::setSecurityAuth(true, false, true);
  NimBLEDevice::setSecurityIOCap(BLE_HS_IO_NO_INPUT_OUTPUT);

  NimBLEServer* servidor = NimBLEDevice::createServer();
  servidor->setCallbacks(&alConectar);
  servidor->advertiseOnDisconnect(true);
  hid = new NimBLEHIDDevice(servidor);
  hid->setManufacturer("Fabrica de Agentes");
  hid->setPnp(0x02, 0x303A, 0x4646, 0x0100);  // USB VID de Espressif
  hid->setHidInfo(0x00, 0x01);  // país 0, puede despertar al anfitrión
  hid->setReportMap(const_cast<uint8_t*>(MAPA_HID), sizeof MAPA_HID);
  entradaTeclado = hid->getInputReport(ID_TECLADO);
  entradaRaton = hid->getInputReport(ID_RATON);
  hid->getOutputReport(ID_TECLADO);  // LED de mayúsculas, etc.
  hid->setBatteryLevel(100);

  NimBLEAdvertising* anuncio = NimBLEDevice::getAdvertising();
  anuncio->setAppearance(0x03C1);  // «teclado» (Assigned Numbers)
  anuncio->addServiceUUID(hid->getHidService()->getUUID());
  anuncio->setName("Fabrica-Teclado");
  anuncio->start();
  Serial.println("Empareja «Fabrica-Teclado» desde el anfitrión");
}

uint32_t ultimaPulsacion = 0;

void loop() {
  if (digitalRead(PIN_BOTON) == LOW &&
      millis() - ultimaPulsacion > 500) {
    ultimaPulsacion = millis();
    atender("t Hola desde ESP32\n");
  }
  while (Serial.available()) {
    const char c = Serial.read();
    if (c == '\n') {
      orden.trim();
      atender(orden);
      orden = "";
    } else {
      orden += c;
    }
  }
}
