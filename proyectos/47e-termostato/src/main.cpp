// Capítulo 47 — Termostato Zigbee: coordinador que recibe la
// temperatura de los sensores 47a y enciende la calefacción (un relé)
// con histéresis.
#include <Arduino.h>
#ifndef ZIGBEE_MODE_ZCZR
#error "Compila con -DZIGBEE_MODE_ZCZR y la partición zigbee_zczr.csv"
#endif
#include "Zigbee.h"

// entrada del módulo de relé (activo en alto)
constexpr uint8_t PIN_RELE = 22;
constexpr uint8_t PIN_BOTON = 9;  // BOOT: abre la red 180 s más
constexpr uint8_t ENDPOINT = 1;
constexpr float CONSIGNA = 21.0f;  // °C
// enciende por debajo de 20,5 y apaga por encima de 21,5
constexpr float HISTERESIS = 0.5f;
// sin medidas en 15 min: apaga por seguridad
constexpr uint32_t SIN_DATOS_MS = 15UL * 60 * 1000;

ZigbeeThermostat termostato(ENDPOINT);
volatile float ultimaTemp = NAN;
volatile uint32_t ultimaMedidaMs = 0;
bool calefaccion = false;

void alRecibirTemp(float t, uint8_t ep, esp_zb_zcl_addr_t origen) {
  ultimaTemp = t;  // si hay varios sensores, gana el último que informa
  ultimaMedidaMs = millis();
  Serial.printf("%.2f °C de 0x%04x (ep %u)\n", t, origen.u.short_addr,
                ep);
}

void alRecibirConfig(float minimo, float maximo, float tolerancia) {
  Serial.printf("Sensor: de %.1f a %.1f °C, tolerancia %.2f °C\n",
                minimo, maximo, tolerancia);
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_RELE, OUTPUT);
  digitalWrite(PIN_RELE, LOW);
  pinMode(PIN_BOTON, INPUT_PULLUP);
  termostato.setManufacturerAndModel("LibroESP32",
                                     "LibroTermostato47e");
  termostato.onTempReceiveWithSource(alRecibirTemp);
  termostato.onTempConfigReceive(alRecibirConfig);
  termostato.allowMultipleBinding(true);
  Zigbee.addEndpoint(&termostato);
  Zigbee.setRebootOpenNetwork(180);
  if (!Zigbee.begin(ZIGBEE_COORDINATOR)) ESP.restart();
  Serial.printf("Termostato en el canal %u; consigna %.1f ± %.1f °C\n",
                esp_zb_get_current_channel(), CONSIGNA, HISTERESIS);
}

void loop() {
  // Cuando un sensor se enlaza, se le pide su rango y se le configura
  // el informe: como mínimo cada 10 s, como máximo cada 300 s, o si
  // cambia 0,2 °C
  static size_t enlazados = 0;
  auto lista = termostato.getBoundDevices();
  if (lista.size() != enlazados) {
    enlazados = lista.size();
    for (auto *d : lista) {
      termostato.getTemperatureSettings(d->endpoint, d->short_addr);
      termostato.setTemperatureReporting(d->endpoint, d->short_addr, 10,
                                         300, 0.2);
    }
  }
  // Control todo o nada con histéresis
  float t = ultimaTemp;
  bool datosFrescos =
      ultimaMedidaMs && millis() - ultimaMedidaMs < SIN_DATOS_MS;
  bool antes = calefaccion;
  if (!datosFrescos || isnan(t)) {
    calefaccion = false;
  } else if (t < CONSIGNA - HISTERESIS) {
    calefaccion = true;
  } else if (t > CONSIGNA + HISTERESIS) {
    calefaccion = false;
  }
  if (calefaccion != antes) {
    digitalWrite(PIN_RELE, calefaccion);
    Serial.printf("Calefacción %s\n",
                  calefaccion ? "ENCENDIDA" : "apagada");
  }
  if (digitalRead(PIN_BOTON) == LOW) {
    Zigbee.openNetwork(180);
    Serial.println("Red abierta 180 s");
    while (digitalRead(PIN_BOTON) == LOW) delay(10);
  }
  delay(100);
}
