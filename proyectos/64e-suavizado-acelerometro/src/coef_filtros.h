// Coeficientes del suavizado del acelerómetro 64e (fs = 1 kHz).
// ARCHIVO GENERADO por python -m dsp.cabeceras: no lo edites a
// mano; cambia el diseño en repo/python/dsp/cabeceras.py.
#pragma once
#include <stdint.h>

// Paso bajo por ventana de Hamming, 41 coef., 15 Hz
constexpr int FIR_ACEL_N = 41;
alignas(16) const float FIR_ACEL_F32[FIR_ACEL_N] = {
     2.04641830e-03f,  2.36691353e-03f,  3.03948962e-03f,
     4.11590753e-03f,  5.63218973e-03f,  7.60591149e-03f,
     1.00343009e-02f,  1.28932659e-02f,  1.61374225e-02f,
     1.97011476e-02f,  2.35006297e-02f,  2.74368401e-02f,
     3.13992981e-02f,  3.52704641e-02f,  3.89305588e-02f,
     4.22625852e-02f,  4.51573149e-02f,  4.75180018e-02f,
     4.92645959e-02f,  5.03372546e-02f,  5.06989800e-02f,
     5.03372546e-02f,  4.92645959e-02f,  4.75180018e-02f,
     4.51573149e-02f,  4.22625852e-02f,  3.89305588e-02f,
     3.52704641e-02f,  3.13992981e-02f,  2.74368401e-02f,
     2.35006297e-02f,  1.97011476e-02f,  1.61374225e-02f,
     1.28932659e-02f,  1.00343009e-02f,  7.60591149e-03f,
     5.63218973e-03f,  4.11590753e-03f,  3.03948962e-03f,
     2.36691353e-03f,  2.04641830e-03f};
const int16_t FIR_ACEL_Q15[FIR_ACEL_N] = {
        67,     78,    100,    135,    185,    249,    329,    422,
       529,    646,    770,    899,   1029,   1156,   1276,   1385,
      1480,   1557,   1614,   1649,   1661,   1649,   1614,   1557,
      1480,   1385,   1276,   1156,   1029,    899,    770,    646,
       529,    422,    329,    249,    185,    135,    100,     78,
        67};

// Butterworth de orden 2 a 15 Hz
// Cada fila: b0, b1, b2, a1, a2 (a0 = 1).
constexpr int SOS_ACEL_SECCIONES = 1;
const float SOS_ACEL_F32[SOS_ACEL_SECCIONES][5] = {
    { 2.08056714e-03f,  4.16113427e-03f,  2.08056714e-03f,
     -1.86689228e+00f,  8.75214548e-01f}};
const int16_t SOS_ACEL_Q14[SOS_ACEL_SECCIONES][5] = {
    {    34,     68,     34,
     -30587,  14340}};
