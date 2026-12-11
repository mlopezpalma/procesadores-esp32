// Capítulo 35 — Imágenes JPEG y PNG en una TFT con LovyanGFX.
// Las lee de LittleFS (sube data/ con: pio run -t uploadfs) y, si
// hay una microSD con los mismos archivos, también de ella. La SD
// comparte el bus SPI con la pantalla (CS distintos).
#include <Arduino.h>
#include <LittleFS.h>
#include <SD.h>
#include <SPI.h>
#include "pantalla.h"

LGFX tft;

// Dibuja los dos archivos de un sistema de archivos y mide el tiempo
void mostrar(fs::FS &fs, const char *origen) {
  tft.fillScreen(TFT_BLACK);
  uint32_t t0 = micros();
  // El decodificador JPEG trabaja por bloques de 8 x 8 o 16 x 16:
  // nunca necesita la imagen entera en RAM
  const bool okJpg = tft.drawJpgFile(fs, "/prueba.jpg", 0, 0);
  const uint32_t usJpg = micros() - t0;
  t0 = micros();
  // El PNG lleva canal alfa: se mezcla con lo que ya hay debajo
  const bool okPng = tft.drawPngFile(fs, "/icono.png", 72, 112);
  const uint32_t usPng = micros() - t0;
  tft.setTextColor(TFT_WHITE, TFT_BLACK);
  tft.setTextSize(2);
  tft.setCursor(4, 230);
  tft.printf("%s", origen);
  tft.setCursor(4, 260);
  tft.printf("JPEG %s %lu ms", okJpg ? "ok" : "NO", usJpg / 1000);
  tft.setCursor(4, 285);
  tft.printf("PNG  %s %lu ms", okPng ? "ok" : "NO", usPng / 1000);
  Serial.printf("%s: JPEG %s en %lu us, PNG %s en %lu us\n", origen,
                okJpg ? "ok" : "falla", usJpg, okPng ? "ok" : "falla",
                usPng);
}

void setup() {
  Serial.begin(115200);
  ledcAttach(PIN_BL, 5000, 8);
  ledcWrite(PIN_BL, 255);
  pinMode(PIN_SD_CS, OUTPUT);
  digitalWrite(PIN_SD_CS, HIGH);       // la SD callada al arrancar
  tft.init();
  if (!LittleFS.begin()) {
    Serial.println("LittleFS no monta: ¿has hecho uploadfs?");
  }
}

void loop() {
  mostrar(LittleFS, "LittleFS");
  delay(4000);
  static bool sdLista = false;
  if (!sdLista) {
    SPI.begin(PIN_SCK, PIN_MISO, PIN_MOSI);
    sdLista = SD.begin(PIN_SD_CS, SPI, 20000000);
    if (!sdLista) Serial.println("Sin microSD: solo LittleFS");
  }
  if (sdLista) {
    mostrar(SD, "microSD");
    delay(4000);
  }
}
