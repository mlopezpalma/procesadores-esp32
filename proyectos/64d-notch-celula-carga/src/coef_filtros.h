// Coeficientes de la célula de carga 64d (HX711 a 80 muestras/s).
// ARCHIVO GENERADO por python -m dsp.cabeceras: no lo edites a
// mano; cambia el diseño en repo/python/dsp/cabeceras.py.
#pragma once
#include <stdint.h>

// Notch de 30 Hz, Q = 5: los 50 Hz de la red aparecen en |50 - 80| = 30
// Hz
// Cada fila: b0, b1, b2, a1, a2 (a0 = 1).
constexpr int SOS_NOTCH_RED50_SECCIONES = 1;
const float SOS_NOTCH_RED50_F32[SOS_NOTCH_RED50_SECCIONES][5] = {
    { 9.33959117e-01f,  1.32081765e+00f,  9.33959117e-01f,
      1.32081765e+00f,  8.67918235e-01f}};
const int16_t SOS_NOTCH_RED50_Q14[SOS_NOTCH_RED50_SECCIONES][5] = {
    { 15302,  21640,  15302,
      21640,  14220}};

// Notch de 20 Hz, Q = 5: los 60 Hz aparecen en |60 - 80| = 20 Hz
// Cada fila: b0, b1, b2, a1, a2 (a0 = 1).
constexpr int SOS_NOTCH_RED60_SECCIONES = 1;
const float SOS_NOTCH_RED60_F32[SOS_NOTCH_RED60_SECCIONES][5] = {
    { 9.09090909e-01f, -1.11331527e-16f,  9.09090909e-01f,
     -1.11331527e-16f,  8.18181818e-01f}};
const int16_t SOS_NOTCH_RED60_Q14[SOS_NOTCH_RED60_SECCIONES][5] = {
    { 14895,      0,  14895,
          0,  13405}};

// Butterworth de orden 4 a 3 Hz: antialiasing antes de diezmar por 8
// (80 -> 10 Hz)
// Cada fila: b0, b1, b2, a1, a2 (a0 = 1).
constexpr int SOS_DIEZMA_SECCIONES = 2;
const float SOS_DIEZMA_F32[SOS_DIEZMA_SECCIONES][5] = {
    { 1.13640861e-02f,  2.27281721e-02f,  1.13640861e-02f,
     -1.59971967e+00f,  6.45176015e-01f},
    { 1.26820778e-02f,  2.53641557e-02f,  1.26820778e-02f,
     -1.78525306e+00f,  8.35981369e-01f}};
const int16_t SOS_DIEZMA_Q14[SOS_DIEZMA_SECCIONES][5] = {
    {   186,    372,    186,
     -26210,  10571},
    {   208,    416,    208,
     -29250,  13697}};
