// Capítulo 12 — Lectura de una flash W25Q con spi_master y DMA.
// Lee 4096 B con una sola transacción de DMA y mide el tiempo.
// Después encadena dos lecturas en cola (doble búfer): mientras el
// DMA llena un búfer, la CPU suma el otro.
#include <Arduino.h>
#include <driver/spi_master.h>
#include <esp_heap_caps.h>
#include <esp_timer.h>
#include "pines_spi.h"

constexpr spi_host_device_t BUS = SPI2_HOST;   // existe en todas
constexpr size_t BLOQUE = 4096;                // bytes por lectura
constexpr int RELOJ_HZ = 20 * 1000 * 1000;     // 0x03 admite 20 MHz
constexpr uint8_t ORDEN_LEER = 0x03;

spi_device_handle_t flash;
uint8_t *bufer[2];                 // en memoria apta para DMA

void iniciarBus() {
  spi_bus_config_t bus = {};
  bus.mosi_io_num = PIN_MOSI;
  bus.miso_io_num = PIN_MISO;
  bus.sclk_io_num = PIN_SCK;
  bus.quadwp_io_num = -1;          // sin QSPI: WP y HD no se usan
  bus.quadhd_io_num = -1;
  bus.max_transfer_sz = BLOQUE;
  ESP_ERROR_CHECK(spi_bus_initialize(BUS, &bus, SPI_DMA_CH_AUTO));

  spi_device_interface_config_t dev = {};
  dev.command_bits = 8;            // fase de orden: 0x03
  dev.address_bits = 24;           // fase de dirección: 3 bytes
  dev.mode = 0;
  dev.clock_speed_hz = RELOJ_HZ;
  dev.spics_io_num = PIN_CS;       // el periférico mueve CS
  dev.flags = SPI_DEVICE_HALFDUPLEX;
  dev.queue_size = 2;
  ESP_ERROR_CHECK(spi_bus_add_device(BUS, &dev, &flash));
}

// Prepara una lectura de BLOQUE bytes desde `direccion`
void preparar(spi_transaction_t &t, uint32_t direccion, uint8_t *b) {
  t = {};
  t.cmd = ORDEN_LEER;
  t.addr = direccion;
  t.rxlength = BLOQUE * 8;         // en bits
  t.rx_buffer = b;
}

uint32_t suma(const uint8_t *b) {
  uint32_t s = 0;
  for (size_t i = 0; i < BLOQUE; i++) s += b[i];
  return s;
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  for (auto &b : bufer) {
    b = (uint8_t *)heap_caps_malloc(BLOQUE, MALLOC_CAP_DMA);
    if (b == nullptr) Serial.println("Sin memoria DMA");
  }
  iniciarBus();
}

void loop() {
  // 1) Una lectura aislada: cola, espera y tiempo total
  spi_transaction_t t, *hecha;
  preparar(t, 0, bufer[0]);
  int64_t t0 = esp_timer_get_time();
  ESP_ERROR_CHECK(spi_device_queue_trans(flash, &t, portMAX_DELAY));
  ESP_ERROR_CHECK(spi_device_get_trans_result(flash, &hecha,
                                              portMAX_DELAY));
  int64_t us = esp_timer_get_time() - t0;
  Serial.printf("4096 B en %lld us (%.2f MB/s), suma=%lu\n",
                (long long)us, (float)BLOQUE / us,
                (unsigned long)suma(bufer[0]));

  // 2) Doble búfer: 16 bloques (64 KB) seguidos
  spi_transaction_t tr[2];
  uint32_t total = 0;
  t0 = esp_timer_get_time();
  preparar(tr[0], 0, bufer[0]);
  spi_device_queue_trans(flash, &tr[0], portMAX_DELAY);
  for (int k = 0; k < 16; k++) {
    if (k + 1 < 16) {              // pide ya el siguiente bloque
      const int s = (k + 1) % 2;
      preparar(tr[s], (k + 1) * BLOQUE, bufer[s]);
      spi_device_queue_trans(flash, &tr[s], portMAX_DELAY);
    }
    spi_device_get_trans_result(flash, &hecha, portMAX_DELAY);
    total += suma((uint8_t *)hecha->rx_buffer);   // CPU trabaja
  }
  us = esp_timer_get_time() - t0;
  Serial.printf("64 KB en %lld us (%.2f MB/s), suma=%lu\n\n",
                (long long)us, 16.0f * BLOQUE / us,
                (unsigned long)total);
  delay(3000);
}
