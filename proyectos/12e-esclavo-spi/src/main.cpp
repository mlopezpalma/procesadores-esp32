// Capítulo 12 — Un ESP32 como esclavo SPI (driver spi_slave de
// ESP-IDF) y otro como maestro (entornos maestro-*, con la opción
// ROL_MAESTRO). Cada segundo intercambian 32 bytes de texto.
#include <Arduino.h>
#include "pines_spi.h"

constexpr size_t LARGO = 32;       // bytes por transacción (mult. de 4)

#ifdef ROL_MAESTRO
#include <SPI.h>
constexpr uint32_t RELOJ_HZ = 1000000;   // 1 MHz: margen al esclavo
uint8_t tx[LARGO], rx[LARGO];

void setup() {
  Serial.begin(115200);
  delay(1500);
  pinMode(PIN_CS, OUTPUT);
  digitalWrite(PIN_CS, HIGH);
  SPI.begin(PIN_SCK, PIN_MISO, PIN_MOSI, PIN_CS);
  Serial.println("Maestro SPI listo");
}

void loop() {
  static uint32_t n = 0;
  memset(tx, 0, LARGO);
  snprintf((char *)tx, LARGO, "maestro n=%lu", (unsigned long)n++);
  SPI.beginTransaction(SPISettings(RELOJ_HZ, MSBFIRST, SPI_MODE0));
  digitalWrite(PIN_CS, LOW);
  delayMicroseconds(20);           // el esclavo necesita un margen
  SPI.transferBytes(tx, rx, LARGO);
  digitalWrite(PIN_CS, HIGH);
  SPI.endTransaction();
  rx[LARGO - 1] = 0;
  Serial.printf("Enviado: %-16s Recibido: %s\n", (char *)tx,
                (char *)rx);
  delay(1000);
}

#else  // ---------------------------------------------- esclavo
#include <driver/spi_slave.h>
#include <esp_heap_caps.h>
constexpr spi_host_device_t BUS = SPI2_HOST;
uint8_t *tx, *rx;                  // búferes aptos para DMA

void setup() {
  Serial.begin(115200);
  delay(1500);
  tx = (uint8_t *)heap_caps_malloc(LARGO, MALLOC_CAP_DMA);
  rx = (uint8_t *)heap_caps_malloc(LARGO, MALLOC_CAP_DMA);
  spi_bus_config_t bus = {};
  bus.mosi_io_num = PIN_MOSI;
  bus.miso_io_num = PIN_MISO;
  bus.sclk_io_num = PIN_SCK;
  bus.quadwp_io_num = -1;
  bus.quadhd_io_num = -1;
  spi_slave_interface_config_t cfg = {};
  cfg.mode = 0;
  cfg.spics_io_num = PIN_CS;
  cfg.queue_size = 1;
  pinMode(PIN_CS, INPUT_PULLUP);   // CS a 1 si falta el maestro
  ESP_ERROR_CHECK(spi_slave_initialize(BUS, &bus, &cfg,
                                       SPI_DMA_CH_AUTO));
  Serial.println("Esclavo SPI listo");
}

void loop() {
  static uint32_t n = 0;
  memset(tx, 0, LARGO);
  memset(rx, 0, LARGO);
  snprintf((char *)tx, LARGO, "esclavo n=%lu", (unsigned long)n++);
  spi_slave_transaction_t t = {};
  t.length = LARGO * 8;            // máximo que se acepta, en bits
  t.tx_buffer = tx;
  t.rx_buffer = rx;
  // Bloquea hasta que el maestro baje y suba CS
  ESP_ERROR_CHECK(spi_slave_transmit(BUS, &t, portMAX_DELAY));
  rx[LARGO - 1] = 0;
  Serial.printf("Recibidos %u bits: %s\n", (unsigned)t.trans_len,
                (char *)rx);
}
#endif
