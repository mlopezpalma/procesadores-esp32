// Capítulo 23, proyecto g — Lector RFID RC522 (MFRC522) por SPI.
// Lee el identificador (UID) de las tarjetas y llaveros MIFARE de
// 13,56 MHz, dice de qué tipo son y lo compara con una lista de
// tarjetas autorizadas, como el control de acceso de una puerta.
#include <Arduino.h>
#include <MFRC522.h>
#include <SPI.h>

// SPI por defecto de cada placa (pins_arduino.h) y el reinicio:
#if CONFIG_IDF_TARGET_ESP32
constexpr int PIN_RST = 4;
#elif CONFIG_IDF_TARGET_ESP32S2
constexpr int PIN_RST = 33;
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr int PIN_RST = 14;
#elif CONFIG_IDF_TARGET_ESP32C3
constexpr int PIN_RST = 1;
#elif CONFIG_IDF_TARGET_ESP32C6
constexpr int PIN_RST = 22;
#endif
constexpr int PIN_SS = SS;   // la patilla «SDA» del módulo es el CS

// UID autorizados (4 bytes): cámbialos por los de tus tarjetas
const uint8_t AUTORIZADAS[][4] = {{0xDE, 0xAD, 0xBE, 0xEF},
                                  {0x12, 0x34, 0x56, 0x78}};

MFRC522 lector(PIN_SS, PIN_RST);

bool autorizada(const MFRC522::Uid &uid) {
  if (uid.size != 4) return false;
  for (auto &a : AUTORIZADAS) {
    if (memcmp(a, uid.uidByte, 4) == 0) return true;
  }
  return false;
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  SPI.begin(SCK, MISO, MOSI, PIN_SS);
  lector.PCD_Init();
  // Registro VersionReg: 0x91 o 0x92 en un MFRC522 auténtico;
  // 0x00 o 0xFF significa que no hay comunicación SPI.
  lector.PCD_DumpVersionToSerial();
  Serial.println("Acerca una tarjeta...");
}

void loop() {
  if (!lector.PICC_IsNewCardPresent()) return;   // REQA / WUPA
  if (!lector.PICC_ReadCardSerial()) return;     // anticolisión
  Serial.print("UID:");
  for (byte i = 0; i < lector.uid.size; i++) {
    Serial.printf(" %02X", lector.uid.uidByte[i]);
  }
  auto tipo = lector.PICC_GetType(lector.uid.sak);
  Serial.printf("  SAK %02X  ", lector.uid.sak);
  Serial.print(lector.PICC_GetTypeName(tipo));
  Serial.println(autorizada(lector.uid) ? "  -> PERMITIDO"
                                        : "  -> denegado");
  lector.PICC_HaltA();        // la tarjeta calla hasta que salga
  lector.PCD_StopCrypto1();
}
