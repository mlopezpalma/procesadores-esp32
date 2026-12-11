// Decodificador de las tramas UART del HLK-LD2410, byte a byte.
// Formato del protocolo serie de Hi-Link (V1.02, V1.07):
//   datos: F4 F3 F2 F1 | lon (2 B) | tipo | AA | ... | 55 00 |
//          F8 F7 F6 F5
//   órdenes y respuestas: FD FC FB FA | lon | palabra | ... |
//          04 03 02 01
// C++ puro: lo compila también la prueba de python/tests en el PC.
#pragma once
#include <cstdint>
#include <cstring>

namespace ld2410 {

constexpr uint8_t CAB_DATOS[4] = {0xF4, 0xF3, 0xF2, 0xF1};
constexpr uint8_t FIN_DATOS[4] = {0xF8, 0xF7, 0xF6, 0xF5};
constexpr uint8_t CAB_ORDEN[4] = {0xFD, 0xFC, 0xFB, 0xFA};
constexpr uint8_t FIN_ORDEN[4] = {0x04, 0x03, 0x02, 0x01};
constexpr int MAX_PUERTAS = 9;  // puertas 0..8, de 0,75 m

struct Datos {
  bool ingenieria;
  uint8_t estado;        // 0 nadie, 1 mov., 2 reposo, 3 ambos
  uint16_t distMov, distRep, distDet;  // cm
  uint8_t energiaMov, energiaRep;      // 0..100
  uint8_t puertaMaxMov, puertaMaxRep;
  uint8_t energiasMov[MAX_PUERTAS], energiasRep[MAX_PUERTAS];
};

inline uint16_t u16(const uint8_t* p) { return p[0] | (p[1] << 8); }

class Lector {
 public:
  Datos datos{};
  uint16_t ultimaRespuesta = 0;  // palabra de la última respuesta
  bool respuestaOk = false;

  // Mete un byte; devuelve true cuando hay una trama de datos nueva.
  bool meter(uint8_t b) {
    if (n_ < 4) {                      // buscando la cabecera
      if (n_ == 0) orden_ = (b == CAB_ORDEN[0]);
      const uint8_t* cab = orden_ ? CAB_ORDEN : CAB_DATOS;
      if (b != cab[n_]) {
        n_ = 0;
        if (b == CAB_DATOS[0] || b == CAB_ORDEN[0]) return meter(b);
        return false;
      }
    }
    buf_[n_++] = b;
    if (n_ == 6) {
      lon_ = u16(buf_ + 4);
      if (lon_ > sizeof(buf_) - 10) { n_ = 0; return false; }
    }
    if (n_ < 6 || n_ < 10 + lon_) return false;
    n_ = 0;                            // trama completa
    const uint8_t* fin = orden_ ? FIN_ORDEN : FIN_DATOS;
    if (memcmp(buf_ + 6 + lon_, fin, 4) != 0) return false;
    return orden_ ? respuesta(buf_ + 6) : decodificar(buf_ + 6, lon_);
  }

 private:
  uint8_t buf_[64];
  uint16_t n_ = 0, lon_ = 0;
  bool orden_ = false;

  bool respuesta(const uint8_t* c) {
    ultimaRespuesta = u16(c) & 0xFEFF;  // quita el bit 0x0100
    respuestaOk = u16(c + 2) == 0;
    return false;
  }

  bool decodificar(const uint8_t* c, uint16_t lon) {
    if (lon < 13 || c[1] != 0xAA) return false;
    if (c[lon - 2] != 0x55 || c[lon - 1] != 0x00) return false;
    Datos d{};
    d.ingenieria = c[0] == 0x01;
    d.estado = c[2];
    d.distMov = u16(c + 3);
    d.energiaMov = c[5];
    d.distRep = u16(c + 6);
    d.energiaRep = c[8];
    d.distDet = u16(c + 9);
    if (d.ingenieria) {
      d.puertaMaxMov = c[11];
      d.puertaMaxRep = c[12];
      int nm = d.puertaMaxMov + 1, nr = d.puertaMaxRep + 1;
      if (nm > MAX_PUERTAS || nr > MAX_PUERTAS || 13 + nm + nr > lon)
        return false;
      memcpy(d.energiasMov, c + 13, nm);
      memcpy(d.energiasRep, c + 13 + nm, nr);
    }
    datos = d;
    return true;
  }
};

// Trama de una orden: palabra, valor y longitud del valor.
inline int orden(uint8_t* out, uint16_t palabra, const uint8_t* valor,
                 int nValor) {
  memcpy(out, CAB_ORDEN, 4);
  out[4] = uint8_t(2 + nValor);
  out[5] = 0;
  out[6] = palabra & 0xFF;
  out[7] = palabra >> 8;
  if (nValor) memcpy(out + 8, valor, nValor);
  memcpy(out + 8 + nValor, FIN_ORDEN, 4);
  return 12 + nValor;
}

}  // namespace ld2410
