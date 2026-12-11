// Capítulo 47 — Endpoint Zigbee con un cluster propio: contador de
// pulsos. Cluster 0xFC10, en la zona de los fabricantes (de 0xFC00 a
// 0xFFFF); ZBOSS ya usa 0xFC00 (Tunnel) y 0xFC01 (IR Blaster), según
// zb_zcl_common.h. Rol servidor, tres atributos:
// - 0x0000 pulsos: uint32, solo lectura, se informa;
// - 0x0001 periodo: uint16, lectura y escritura, segundos entre
//   informes (de 5 a 3600);
// - 0x0002 puesta_a_cero: booleano; escribir true pone los pulsos a 0.
// Los mismos números están en repo/z2m/libro_contador.mjs: una prueba
// los compara.
#pragma once
#include "Zigbee.h"

constexpr uint16_t CLUSTER_CONTADOR = 0xFC10;
constexpr uint16_t ATTR_PULSOS = 0x0000;
constexpr uint16_t ATTR_PERIODO = 0x0001;
constexpr uint16_t ATTR_PUESTA_A_CERO = 0x0002;
constexpr uint16_t PERIODO_MIN_S = 5;
constexpr uint16_t PERIODO_MAX_S = 3600;

class ContadorZigbee : public ZigbeeEP {
 public:
  explicit ContadorZigbee(uint8_t endpoint);
  bool ponerPulsos(uint32_t pulsos);  // actualiza el atributo local
  bool informar();  // envía Report Attributes de los pulsos
  uint16_t periodo() const { return _periodo; }
  void alPonerACero(void (*f)()) { _alPonerACero = f; }

 private:
  void zbAttributeSet(
      const esp_zb_zcl_set_attr_value_message_t *mensaje) override;
  uint16_t _periodo = 60;
  void (*_alPonerACero)() = nullptr;
};
