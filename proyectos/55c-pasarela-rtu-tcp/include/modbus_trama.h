// Tramas Modbus para la pasarela 55c: CRC-16/MODBUS, paso de una
// petición Modbus TCP (MBAP) a RTU y de la respuesta RTU a TCP.
// C++ puro, sin Arduino: la prueba del libro lo compila en el PC con
// g++ y lo compara con modbus/pasarela.py con las mismas tramas.
#pragma once
#include <cstddef>
#include <cstdint>

namespace modbus {

constexpr uint8_t EXC_CAMINO = 0x0A;         // GATEWAY PATH UNAVAILABLE
constexpr uint8_t EXC_SIN_RESPUESTA = 0x0B;  // TARGET FAILED TO RESPOND
constexpr size_t MAX_RTU = 256;              // ADU RTU máxima
constexpr size_t MAX_TCP = 260;              // ADU TCP máxima

// CRC-16/MODBUS bit a bit: 0xFFFF inicial, polinomio reflejado 0xA001
inline uint16_t crc16(const uint8_t* p, size_t n) {
  uint16_t crc = 0xFFFF;
  while (n--) {
    crc ^= *p++;
    for (int k = 0; k < 8; k++)
      crc = (crc & 1) ? (crc >> 1) ^ 0xA001 : crc >> 1;
  }
  return crc;
}

// Añade el CRC al final (byte bajo primero); devuelve la longitud nueva
inline size_t anadirCrc(uint8_t* p, size_t n) {
  const uint16_t c = crc16(p, n);
  p[n] = c & 0xFF;
  p[n + 1] = c >> 8;
  return n + 2;
}

// El CRC calculado sobre toda la trama, CRC incluido, vale 0
inline bool crcCorrecto(const uint8_t* p, size_t n) {
  return n >= 4 && crc16(p, n) == 0;
}

inline uint16_t u16(const uint8_t* p) {
  return uint16_t(p[0] << 8 | p[1]);
}

// Petición TCP -> RTU. Devuelve la longitud RTU o -1 si la cabecera
// MBAP no es válida. tid y uid salen por referencia.
inline int mbapARtu(const uint8_t* tcp, size_t n, uint8_t* rtu,
                    uint16_t& tid, uint8_t& uid) {
  if (n < 8 || n > MAX_TCP) return -1;
  if (u16(tcp + 2) != 0) return -1;           // protocolo: 0 = Modbus
  if (u16(tcp + 4) != n - 6) return -1;       // longitud que no cuadra
  tid = u16(tcp);
  uid = tcp[6];
  for (size_t i = 6; i < n; i++) rtu[i - 6] = tcp[i];
  return int(anadirCrc(rtu, n - 6));
}

// Respuesta RTU (con CRC) -> respuesta TCP con el mismo tid; -1 si
// el CRC falla
inline int rtuAMbap(uint16_t tid, const uint8_t* rtu, size_t n,
                    uint8_t* tcp) {
  if (!crcCorrecto(rtu, n)) return -1;
  const size_t cuerpo = n - 2;                // unidad + PDU
  tcp[0] = tid >> 8; tcp[1] = tid & 0xFF;
  tcp[2] = 0; tcp[3] = 0;
  tcp[4] = cuerpo >> 8; tcp[5] = cuerpo & 0xFF;
  for (size_t i = 0; i < cuerpo; i++) tcp[6 + i] = rtu[i];
  return int(6 + cuerpo);
}

inline int excepcionMbap(uint16_t tid, uint8_t uid, uint8_t fc,
                         uint8_t codigo, uint8_t* tcp) {
  const uint8_t r[9] = {uint8_t(tid >> 8), uint8_t(tid & 0xFF), 0, 0,
                        0, 3, uid, uint8_t(fc | 0x80), codigo};
  for (int i = 0; i < 9; i++) tcp[i] = r[i];
  return 9;
}

// Bytes totales de una respuesta RTU según su cabeza; -1 si aún no se
// sabe. Sirve para no esperar al silencio de 3,5 caracteres.
inline int longitudRespuesta(const uint8_t* p, size_t n) {
  if (n < 2) return -1;
  const uint8_t fc = p[1];
  if (fc & 0x80) return 5;
  if (fc == 0x05 || fc == 0x06 || fc == 0x0F || fc == 0x10) return 8;
  if (n < 3) return -1;
  return 5 + p[2];
}

// Lo que la pasarela contesta al cliente TCP. rtu = nullptr o nrtu = 0:
// el esclavo no respondió. Devuelve la longitud o -1 si la petición
// no es una ADU TCP válida.
inline int respuestaPasarela(const uint8_t* tcp, size_t n,
                             const uint8_t* rtu, size_t nrtu,
                             uint8_t* out) {
  uint8_t tmp[MAX_RTU + 2];
  uint16_t tid;
  uint8_t uid;
  if (mbapARtu(tcp, n, tmp, tid, uid) < 0) return -1;
  const uint8_t fc = tcp[7];
  if (uid < 1 || uid > 247)
    return excepcionMbap(tid, uid, fc, EXC_CAMINO, out);
  if (rtu == nullptr || nrtu == 0 || rtu[0] != uid)
    return excepcionMbap(tid, uid, fc, EXC_SIN_RESPUESTA, out);
  const int r = rtuAMbap(tid, rtu, nrtu, out);
  if (r < 0) return excepcionMbap(tid, uid, fc, EXC_SIN_RESPUESTA, out);
  return r;
}

// Silencio de fin de trama t3,5 en µs (11 bits por carácter; valor
// fijo de 1750 µs por encima de 19 200 baudios, Serial Line V1.02)
inline uint32_t t35Us(uint32_t baudios) {
  return baudios > 19200 ? 1750 : uint32_t(38500000ULL / baudios);
}

}  // namespace modbus
