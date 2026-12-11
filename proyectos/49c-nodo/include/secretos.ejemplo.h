// Credenciales de la red Thread del libro (valores de EJEMPLO).
// Copia este archivo como secretos.h (está en .gitignore) y cambia
// al menos la clave de red: con estos valores, cualquiera que tenga
// el libro puede unirse a tu red. Los cinco nodos del capítulo 49
// deben usar los MISMOS valores.
#pragma once
#include <stdint.h>

constexpr char RED_NOMBRE[] = "Fabrica49";       // máx. 16 caracteres
constexpr uint8_t RED_CANAL = 15;                // 11..26
constexpr uint16_t RED_PANID = 0x4949;
constexpr uint8_t RED_XPANID[8] = {0x49, 0x49, 0xfa, 0xb1,
                                   0xca, 0x00, 0x00, 0x49};
constexpr uint8_t RED_CLAVE[16] = {0x00, 0x11, 0x22, 0x33,
                                   0x44, 0x55, 0x66, 0x77,
                                   0x88, 0x99, 0xaa, 0xbb,
                                   0xcc, 0xdd, 0xee, 0xff};
