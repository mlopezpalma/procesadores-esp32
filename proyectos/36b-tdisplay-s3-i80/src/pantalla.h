// LilyGO T-Display S3 Touch: ST7789 de 170 × 320 por bus paralelo
// i80 de 8 bits y táctil capacitivo CST816 por I2C (LovyanGFX).
// LCD_WR, LCD_D0… y TP_RESET vienen de la variante de la placa:
// variants/lilygo_t_display_s3/pins_arduino.h (núcleo 3.3.13).
#pragma once
#include <Arduino.h>
#include <LovyanGFX.hpp>

constexpr int8_t LCD_D[8] = {LCD_D0, LCD_D1, LCD_D2, LCD_D3,
                             LCD_D4, LCD_D5, LCD_D6, LCD_D7};
constexpr int8_t TP_INT = TP_INIT;  // 16: así la llama la variante
constexpr uint32_t WR_HZ = 15000000;  // ≈ 1/66 ns (ver texto)

class Pantalla : public lgfx::LGFX_Device {
  lgfx::Panel_ST7789 panel;
  lgfx::Bus_Parallel8 bus;
  lgfx::Light_PWM luz;
  lgfx::Touch_CST816S tactil;

 public:
  Pantalla() {
    auto b = bus.config();
    b.freq_write = WR_HZ;
    b.pin_wr = LCD_WR;
    b.pin_rd = LCD_RD;
    b.pin_rs = LCD_DC;
    for (int i = 0; i < 8; i++) b.pin_data[i] = LCD_D[i];
    bus.config(b);
    panel.setBus(&bus);

    auto p = panel.config();
    p.pin_cs = LCD_CS;
    p.pin_rst = LCD_RES;
    p.panel_width = 170;
    p.panel_height = 320;
    p.offset_x = 35;               // (240 − 170) / 2: RAM de 240
    p.invert = true;               // panel IPS
    panel.config(p);

    auto l = luz.config();
    l.pin_bl = LCD_BL;
    l.freq = 2000;
    l.pwm_channel = 0;
    luz.config(l);
    panel.setLight(&luz);

    auto t = tactil.config();
    t.i2c_port = 0;
    t.i2c_addr = 0x15;
    t.pin_sda = SDA;              // 18
    t.pin_scl = SCL;              // 17
    t.pin_int = TP_INT;
    t.pin_rst = TP_RESET;
    t.freq = 400000;
    t.x_min = 0; t.x_max = 169;
    t.y_min = 0; t.y_max = 319;
    tactil.config(t);
    panel.setTouch(&tactil);
    setPanel(&panel);
  }
};
