// Capítulo 23, proyecto e — UBX a mano: más rápido y menos NMEA.
// Con tramas UBX escritas byte a byte (sin bibliotecas), sube la
// UART del módulo u-blox a 115 200 baudios, desactiva las frases
// GSV, GSA, GLL y VTG, y cambia la frecuencia de navegación a
// FREC_HZ. Después cuenta las frases GGA por segundo para
// comprobarlo. Vale para NEO-6M (hasta 5 Hz) y NEO-M8N.
#include <Arduino.h>
#include "gps_pines.h"
#include "ubx.h"

constexpr uint16_t FREC_HZ = 5;       // NEO-6M: máx. 5 Hz
constexpr uint32_t BAUDIOS_NUEVOS = 115200;

void subirBaudios() {
  // UBX-CFG-PRT (06 00), 20 bytes: puerto 1 (UART1 del módulo),
  // modo 8N1 (0x000008D0), baudios, entrada y salida UBX+NMEA.
  uint8_t c[20] = {1, 0, 0, 0, 0xD0, 0x08, 0, 0};
  memcpy(&c[8], &BAUDIOS_NUEVOS, 4);  // little endian, como el ESP32
  c[12] = 0x03;                       // inProtoMask: UBX + NMEA
  c[14] = 0x03;                       // outProtoMask: UBX + NMEA
  enviarUbx(gpsSerie, 0x06, 0x00, c, sizeof c);
  gpsSerie.flush();                   // espera a que salga entera
  delay(100);
  gpsSerie.updateBaudRate(BAUDIOS_NUEVOS);
}

int apagarFrase(uint8_t idNmea) {
  // UBX-CFG-MSG (06 01), 3 bytes: clase NMEA estándar (0xF0), ID de
  // la frase y tasa 0 en el puerto actual.
  uint8_t c[3] = {0xF0, idNmea, 0};
  enviarUbx(gpsSerie, 0x06, 0x01, c, sizeof c);
  return esperarAck(gpsSerie, 0x06, 0x01);
}

int cambiarFrecuencia(uint16_t hz) {
  // UBX-CFG-RATE (06 08), 6 bytes: measRate en ms, navRate = 1
  // (una solución por medida) y timeRef = 1 (tiempo GPS).
  uint16_t ms = 1000 / hz;
  uint8_t c[6] = {(uint8_t)(ms & 0xFF), (uint8_t)(ms >> 8), 1, 0,
                  1, 0};
  enviarUbx(gpsSerie, 0x06, 0x08, c, sizeof c);
  return esperarAck(gpsSerie, 0x06, 0x08);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  gpsSerie.begin(GPS_BAUDIOS, SERIAL_8N1, PIN_GPS_RX, PIN_GPS_TX);
  delay(500);
  subirBaudios();
  const uint8_t ids[] = {0x03, 0x02, 0x01, 0x05};  // GSV GSA GLL VTG
  for (uint8_t id : ids) {
    Serial.printf("CFG-MSG F0 %02X: %d\n", id, apagarFrase(id));
  }
  Serial.printf("CFG-RATE %u Hz: %d (1 = ACK, 0 = NAK, -1 = nada)\n",
                FREC_HZ, cambiarFrecuencia(FREC_HZ));
}

void loop() {
  // Cuenta las frases GGA (con cualquier talker: GP, GN…) por segundo
  static char ant[5];
  static uint32_t nGga = 0, t0 = millis();
  while (gpsSerie.available()) {
    char c = gpsSerie.read();
    memmove(ant, ant + 1, 4);
    ant[4] = c;
    if (ant[2] == 'G' && ant[3] == 'G' && ant[4] == 'A') nGga++;
  }
  if (millis() - t0 >= 1000) {
    Serial.printf("GGA por segundo: %lu\n", nGga);
    nGga = 0;
    t0 = millis();
  }
}
