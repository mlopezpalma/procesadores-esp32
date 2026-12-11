// Filtros fijos del audio del capítulo 65 (fs = 48 kHz). El ecualizador
// se calcula en la placa con las fórmulas del Audio EQ Cookbook.
// ARCHIVO GENERADO por python -m dsp.cabeceras: no lo edites a
// mano; cambia el diseño en repo/python/dsp/cabeceras.py.
#pragma once
#include <stdint.h>

// Paso alto de 80 Hz, Q = 0,7071 (Audio EQ Cookbook)
// Cada fila: b0, b1, b2, a1, a2 (a0 = 1).
constexpr int SOS_PASO_ALTO_SECCIONES = 1;
const float SOS_PASO_ALTO_F32[SOS_PASO_ALTO_SECCIONES][5] = {
    { 9.92622473e-01f, -1.98524495e+00f,  9.92622473e-01f,
     -1.98519052e+00f,  9.85299373e-01f}};
const int16_t SOS_PASO_ALTO_Q14[SOS_PASO_ALTO_SECCIONES][5] = {
    { 16263, -32526,  16263,
     -32525,  16143}};

// Notch de 50 Hz, Q = 30, contra el zumbido de la red
// Cada fila: b0, b1, b2, a1, a2 (a0 = 1).
constexpr int SOS_ZUMBIDO_SECCIONES = 1;
const float SOS_ZUMBIDO_F32[SOS_ZUMBIDO_SECCIONES][5] = {
    { 9.99890930e-01f, -1.99973903e+00f,  9.99890930e-01f,
     -1.99973903e+00f,  9.99781859e-01f}};
const int16_t SOS_ZUMBIDO_Q14[SOS_ZUMBIDO_SECCIONES][5] = {
    { 16382, -32764,  16382,
     -32764,  16380}};

// Ponderación A de IEC 61672-1:2013 por transformación bilineal
// Cada fila: b0, b1, b2, a1, a2 (a0 = 1).
constexpr int SOS_PONDERACION_A_SECCIONES = 3;
const float SOS_PONDERACION_A_F32[SOS_PONDERACION_A_SECCIONES][5] = {
    { 2.34182564e-01f,  4.68365128e-01f,  2.34182564e-01f,
     -2.24576029e-01f,  1.26085982e-02f},
    { 1.00000000e+00f, -2.00000000e+00f,  1.00000000e+00f,
     -1.89385988e+00f,  8.95149784e-01f},
    { 1.00000000e+00f, -2.00000000e+00f,  1.00000000e+00f,
     -1.99461419e+00f,  9.94621446e-01f}};
