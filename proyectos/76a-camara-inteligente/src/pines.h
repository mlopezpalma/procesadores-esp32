// pines.h — pines externos de la cámara 76a en la XIAO ESP32S3 Sense.
// La cámara y la microSD ya usan sus pines (placa_camara.h y
// tarjeta_sd.h); estos dos son los libres D0 y D1 de la placa.
#pragma once

constexpr int PIN_PRIVACIDAD = 1;  // D0: interruptor a GND = privado
constexpr int PIN_AVISO = 2;       // D1: LED rojo «cámara analizando»
