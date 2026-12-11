// Pines, imágenes, filtros y lógica del automatismo del caso 10. Son
// los del proyecto 07d (capítulo 7), solo para ESP32 y ESP32-S3: los
// pasos 1 a 4 del ciclo de exploración, sin la parte de medida.
#pragma once
#include <Arduino.h>
#include "exploracion_libro.h"

// Pulsadores de las entradas a GND (pull-up interno); LED con 330 Ω.
#if CONFIG_IDF_TARGET_ESP32
constexpr uint8_t PIN_E[4] = {23, 22, 21, 19};  // marcha, paro, E3, E4
constexpr uint8_t PIN_POT = 34;                 // ADC1_CH6 (entrada)
constexpr uint8_t PIN_S[4] = {18, 25, 26, 27};  // S1 a S4
constexpr uint8_t PIN_DIAG = 33;                // alto durante el ciclo
#elif CONFIG_IDF_TARGET_ESP32S3
constexpr uint8_t PIN_E[4] = {4, 5, 6, 7};
constexpr uint8_t PIN_POT = 1;                  // ADC1_CH0
constexpr uint8_t PIN_S[4] = {15, 16, 17, 18};
constexpr uint8_t PIN_DIAG = 8;
#endif

constexpr uint32_t TON_E3 = 200;        // 2 s en llamadas de 10 ms
constexpr uint16_t UMBRAL_ALTO = 2867;  // 70 % de 4095
constexpr uint16_t UMBRAL_BAJO = 2457;  // 60 % de 4095

struct ImagenEntradas {
  uint8_t bits;  // bit i = entrada i activa, ya filtrada
  uint16_t pot;  // potenciómetro filtrado, de 0 a 4095
};
static ImagenEntradas ent;        // imagen de entradas del ciclo
static uint8_t subidas, bajadas;  // flancos de este ciclo
static uint8_t sal;               // imagen de salidas: bit i = S(i+1)
static uint16_t potBruto;         // última lectura sin filtrar
static bool alarma = false;

static void iniciaPines() {
  for (uint8_t p : PIN_E) pinMode(p, INPUT_PULLUP);
  for (uint8_t p : PIN_S) pinMode(p, OUTPUT);
  pinMode(PIN_DIAG, OUTPUT);
}

static uint8_t leeEntradas() {  // paso 1
  uint8_t bruto = 0;
  for (int i = 0; i < 4; i++) {
    if (digitalRead(PIN_E[i]) == LOW) bruto |= 1 << i;
  }
  potBruto = analogRead(PIN_POT);
  return bruto;
}

static void filtra(uint8_t bruto) {  // paso 2
  static plc::FiltroIguales<5> fMarcha;
  static plc::FiltroMayoria<5> fParo;
  static plc::FiltroIntegrador<8, 6, 2> fE3, fE4;
  static plc::Exponencial<3> fPot;
  static bool primera = true;
  if (primera) fPot.inicia(potBruto);
  primera = false;
  uint8_t nueva = 0;
  nueva |= fMarcha.paso(bruto & 1) << 0;
  nueva |= fParo.paso(bruto & 2) << 1;
  nueva |= fE3.paso(bruto & 4) << 2;
  nueva |= fE4.paso(bruto & 8) << 3;
  subidas = nueva & ~ent.bits;
  bajadas = ~nueva & ent.bits;
  ent.bits = nueva;
  ent.pot = fPot.paso(potBruto);
}

static void pon(int i, bool v) {
  sal = v ? (sal | 1 << i) : (sal & ~(1 << i));
}

static void tarea1ms() {  // paso 3
  bool marcha = ent.bits & 1, paro = ent.bits & 2;
  pon(0, (marcha || (sal & 1)) && !paro);
  if (subidas & 8) sal ^= 8;
}
static void tarea10ms() {
  static plc::Ton ton{TON_E3};
  static plc::Histeresis umbral{UMBRAL_ALTO, UMBRAL_BAJO};
  pon(1, ton.paso(ent.bits & 4));
  alarma = umbral.paso(ent.pot);
}
static void tarea100ms() { pon(2, alarma && !(sal & 4)); }

static void escribeSalidas(uint8_t s) {  // paso 4
  for (int i = 0; i < 4; i++) digitalWrite(PIN_S[i], (s >> i) & 1);
}
