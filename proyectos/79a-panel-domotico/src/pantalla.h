// Puerto de LVGL 9 para el panel RGB (esp_lcd) y el GT911.
#pragma once
#include <lvgl.h>

void pantallaIniciar();        // panel, LVGL, búfer y táctil
uint32_t pantallaUltimoToque(); // millis() del último dedo
