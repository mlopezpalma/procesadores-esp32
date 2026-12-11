// Coeficientes de la medida de ciclos 64b (fs = 16 kHz).
// ARCHIVO GENERADO por python -m dsp.cabeceras: no lo edites a
// mano; cambia el diseño en repo/python/dsp/cabeceras.py.
#pragma once
#include <stdint.h>

// Paso bajo de Parks-McClellan de 48 coeficientes (múltiplo de 4, como
// pide ESP-DSP en el S3): paso 0-3 kHz, rechazo desde 4 kHz
constexpr int FIR_REMEZ48_N = 48;
alignas(16) const float FIR_REMEZ48_F32[FIR_REMEZ48_N] = {
    -1.10078665e-03f, -2.51284621e-03f, -1.24946944e-03f,
     2.20793226e-03f,  3.26936331e-03f, -1.55898521e-03f,
    -5.83600499e-03f, -1.16307033e-03f,  7.98739968e-03f,
     6.17506130e-03f, -7.98818667e-03f, -1.31986581e-02f,
     4.10605321e-03f,  2.07681031e-02f,  5.41160151e-03f,
    -2.64261695e-02f, -2.19362062e-02f,  2.64102516e-02f,
     4.72089536e-02f, -1.45011192e-02f, -8.73196260e-02f,
    -2.80337659e-02f,  1.89639241e-01f,  3.96851831e-01f,
     3.96851831e-01f,  1.89639241e-01f, -2.80337659e-02f,
    -8.73196260e-02f, -1.45011192e-02f,  4.72089536e-02f,
     2.64102516e-02f, -2.19362062e-02f, -2.64261695e-02f,
     5.41160151e-03f,  2.07681031e-02f,  4.10605321e-03f,
    -1.31986581e-02f, -7.98818667e-03f,  6.17506130e-03f,
     7.98739968e-03f, -1.16307033e-03f, -5.83600499e-03f,
    -1.55898521e-03f,  3.26936331e-03f,  2.20793226e-03f,
    -1.24946944e-03f, -2.51284621e-03f, -1.10078665e-03f};
const int16_t FIR_REMEZ48_Q15[FIR_REMEZ48_N] = {
       -36,    -82,    -41,     72,    107,    -51,   -191,    -38,
       262,    202,   -262,   -432,    135,    681,    177,   -866,
      -719,    865,   1547,   -475,  -2861,   -919,   6214,  13004,
     13004,   6214,   -919,  -2861,   -475,   1547,    865,   -719,
      -866,    177,    681,    135,   -432,   -262,    202,    262,
       -38,   -191,    -51,    107,     72,    -41,    -82,    -36};

// Butterworth de orden 4, corte a 3,5 kHz
// Cada fila: b0, b1, b2, a1, a2 (a0 = 1).
constexpr int SOS_BUTTER_SECCIONES = 2;
const float SOS_BUTTER_F32[SOS_BUTTER_SECCIONES][5] = {
    { 2.11137424e-01f,  4.22274848e-01f,  2.11137424e-01f,
     -2.04698088e-01f,  4.92477845e-02f},
    { 2.92624140e-01f,  5.85248279e-01f,  2.92624140e-01f,
     -2.83699596e-01f,  4.54196154e-01f}};
const int16_t SOS_BUTTER_Q14[SOS_BUTTER_SECCIONES][5] = {
    {  3459,   6919,   3459,
      -3354,    807},
    {  4794,   9589,   4794,
      -4648,   7442}};
