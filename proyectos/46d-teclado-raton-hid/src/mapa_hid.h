// Capítulo 46d — Descriptor de informes HID (report map) y tabla
// ASCII -> código de tecla. Fuentes: «Device Class Definition for
// HID 1.11» (usb.org), apéndices B.1 y B.2 (teclado y ratón de
// arranque), y «HID Usage Tables», página 0x07 (teclado).
#pragma once
#include <Arduino.h>

constexpr uint8_t ID_TECLADO = 1;
constexpr uint8_t ID_RATON = 2;

const uint8_t MAPA_HID[] = {
    // --- Teclado: informe 1, 8 bytes de entrada, 1 de salida ---
    0x05, 0x01,        // Usage Page (Generic Desktop)
    0x09, 0x06,        // Usage (Keyboard)
    0xA1, 0x01,        // Collection (Application)
    0x85, ID_TECLADO,  //   Report ID (1)
    0x05, 0x07,        //   Usage Page (Keyboard/Keypad)
    0x19, 0xE0,        //   Usage Minimum (Left Control)
    0x29, 0xE7,        //   Usage Maximum (Right GUI)
    0x15, 0x00,        //   Logical Minimum (0)
    0x25, 0x01,        //   Logical Maximum (1)
    0x75, 0x01,        //   Report Size (1)
    0x95, 0x08,        //   Report Count (8): 8 modificadores
    0x81, 0x02,        //   Input (Data, Var, Abs)
    0x95, 0x01,        //   Report Count (1)
    0x75, 0x08,        //   Report Size (8)
    0x81, 0x01,        //   Input (Const): byte reservado
    0x95, 0x05,        //   Report Count (5)
    0x75, 0x01,        //   Report Size (1)
    0x05, 0x08,        //   Usage Page (LEDs)
    0x19, 0x01,        //   Usage Minimum (Num Lock)
    0x29, 0x05,        //   Usage Maximum (Kana)
    0x91, 0x02,        //   Output (Data, Var, Abs): 5 LED
    0x95, 0x01,        //   Report Count (1)
    0x75, 0x03,        //   Report Size (3)
    0x91, 0x01,        //   Output (Const): relleno a 8 bits
    0x95, 0x06,        //   Report Count (6): 6 teclas a la vez
    0x75, 0x08,        //   Report Size (8)
    0x15, 0x00,        //   Logical Minimum (0)
    0x25, 0x65,        //   Logical Maximum (101)
    0x05, 0x07,        //   Usage Page (Keyboard/Keypad)
    0x19, 0x00,        //   Usage Minimum (0)
    0x29, 0x65,        //   Usage Maximum (101)
    0x81, 0x00,        //   Input (Data, Array)
    0xC0,              // End Collection
    // --- Ratón: informe 2, 4 bytes (botones, x, y, rueda) ---
    0x05, 0x01,        // Usage Page (Generic Desktop)
    0x09, 0x02,        // Usage (Mouse)
    0xA1, 0x01,        // Collection (Application)
    0x85, ID_RATON,    //   Report ID (2)
    0x09, 0x01,        //   Usage (Pointer)
    0xA1, 0x00,        //   Collection (Physical)
    0x05, 0x09,        //     Usage Page (Button)
    0x19, 0x01,        //     Usage Minimum (1)
    0x29, 0x03,        //     Usage Maximum (3)
    0x15, 0x00,        //     Logical Minimum (0)
    0x25, 0x01,        //     Logical Maximum (1)
    0x95, 0x03,        //     Report Count (3)
    0x75, 0x01,        //     Report Size (1)
    0x81, 0x02,        //     Input (Data, Var, Abs): 3 botones
    0x95, 0x01,        //     Report Count (1)
    0x75, 0x05,        //     Report Size (5)
    0x81, 0x01,        //     Input (Const): relleno
    0x05, 0x01,        //     Usage Page (Generic Desktop)
    0x09, 0x30,        //     Usage (X)
    0x09, 0x31,        //     Usage (Y)
    0x09, 0x38,        //     Usage (Wheel)
    0x15, 0x81,        //     Logical Minimum (-127)
    0x25, 0x7F,        //     Logical Maximum (127)
    0x75, 0x08,        //     Report Size (8)
    0x95, 0x03,        //     Report Count (3)
    0x81, 0x06,        //     Input (Data, Var, Rel)
    0xC0,              //   End Collection
    0xC0,              // End Collection
};

// Traduce un carácter a (modificador, código de la página 0x07).
// Los códigos son POSICIONES de tecla de un teclado de EE. UU.: el
// anfitrión las traduce con SU distribución (español, francés...).
// Letras, cifras, espacio e Intro coinciden en EE. UU. y España.
inline bool asciiAHid(char c, uint8_t& mod, uint8_t& cod) {
  mod = 0;
  if (c >= 'a' && c <= 'z') { cod = 0x04 + (c - 'a'); return true; }
  if (c >= 'A' && c <= 'Z') {
    mod = 0x02;  // Mayúsculas izquierda
    cod = 0x04 + (c - 'A');
    return true;
  }
  if (c >= '1' && c <= '9') { cod = 0x1E + (c - '1'); return true; }
  if (c == '0') { cod = 0x27; return true; }
  if (c == '\n') { cod = 0x28; return true; }  // Intro
  if (c == ' ') { cod = 0x2C; return true; }
  if (c == '.') { cod = 0x37; return true; }   // igual en ES y US
  return false;  // el resto depende de la distribución
}
