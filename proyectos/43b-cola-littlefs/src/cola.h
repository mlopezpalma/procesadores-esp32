// Cola persistente en LittleFS con reenvío ordenado (capítulo 43).
// Gemela de python/mqtt/cola.py: mismo formato, mismas reglas.
//   /cola.dat: registros MAGIA | seq u32 | ltema u8 | lcarga u16 |
//              tema | carga | crc8, en little endian.
//   /cola.ptr: seq u32 del primero sin confirmar + crc8.
// Se añade al final (nunca se reescribe lo anterior) y un registro
// cortado por un apagón se descarta al arrancar.
#pragma once
#include <Arduino.h>
#include <LittleFS.h>

class Cola {
 public:
  static constexpr uint8_t MAGIA = 0xA5;
  static constexpr size_t CABECERA = 1 + 4 + 1 + 2;
  struct Registro {
    uint32_t seq;
    String tema;
    String carga;
  };

  explicit Cola(size_t limite) : limite_(limite) {}

  // CRC-8/SMBUS: polinomio 0x07, valor inicial 0.
  static uint8_t crc8(const uint8_t* d, size_t n, uint8_t crc = 0) {
    for (size_t i = 0; i < n; i++) {
      crc ^= d[i];
      for (int b = 0; b < 8; b++) {
        crc = (crc & 0x80) ? (crc << 1) ^ 0x07 : crc << 1;
      }
    }
    return crc;
  }

  // Lee el puntero y recorre el archivo; repara la cola si hace falta.
  void begin() {
    primero_ = leerPtr();
    siguienteSeq_ = primero_;
    pendientes_ = 0;
    posPrimero_ = 0;
    bool primeroVisto = false;
    size_t pos = 0;
    Registro r;
    size_t largo;
    while (leer(pos, r, largo)) {
      if (r.seq >= primero_) {
        if (!primeroVisto) {
          posPrimero_ = pos;
          primeroVisto = true;
        }
        pendientes_++;
      }
      siguienteSeq_ = max(siguienteSeq_, r.seq + 1);
      pos += largo;
    }
    if (!primeroVisto) {
      posPrimero_ = pos;
    }
    if (pos != tamano()) {          // cola cortada: se reconstruye
      truncados_++;
      compactar(pos);
    }
  }

  // Añade un mensaje al final. Si no cabe, pierde el más antiguo.
  uint32_t meter(const String& tema, const String& carga) {
    size_t largo = CABECERA + tema.length() + carga.length() + 1;
    while (tamano() + largo > limite_ && pendientes_ > 0) {
      descartados_++;
      confirmar(primero_);          // se da por perdido
      compactar(tamano());
    }
    uint8_t cab[CABECERA];
    cab[0] = MAGIA;
    memcpy(cab + 1, &siguienteSeq_, 4);  // el ESP32 es little endian
    cab[5] = tema.length();
    uint16_t lc = carga.length();
    memcpy(cab + 6, &lc, 2);
    uint8_t crc = crc8(cab + 1, CABECERA - 1);
    crc = crc8((const uint8_t*)tema.c_str(), tema.length(), crc);
    crc = crc8((const uint8_t*)carga.c_str(), carga.length(), crc);
    File f = LittleFS.open(DAT, "a");
    f.write(cab, CABECERA);
    f.print(tema);
    f.print(carga);
    f.write(crc);
    f.close();                      // close escribe los metadatos
    pendientes_++;
    return siguienteSeq_++;
  }

  // El más antiguo sin confirmar; false si la cola está vacía.
  bool siguiente(Registro& r) {
    size_t largo;
    return pendientes_ > 0 && leer(posPrimero_, r, largo);
  }

  // Llega el PUBACK del registro seq: solo cuenta si es el primero.
  void confirmar(uint32_t seq) {
    Registro r;
    size_t largo;
    if (pendientes_ == 0 || seq != primero_ ||
        !leer(posPrimero_, r, largo)) {
      return;
    }
    primero_ = seq + 1;
    escribirPtr(primero_);
    pendientes_--;
    posPrimero_ += largo;
    if (pendientes_ == 0) {
      LittleFS.remove(DAT);         // vacía: se borra entera
      posPrimero_ = 0;
    } else if (posPrimero_ > limite_ / 2) {
      compactar(tamano());          // la mitad ya está confirmada
    }
  }

  size_t pendientes() const { return pendientes_; }
  uint32_t descartados() const { return descartados_; }
  uint32_t truncados() const { return truncados_; }
  size_t tamano() {
    File f = LittleFS.open(DAT, "r");
    size_t t = f ? f.size() : 0;
    f.close();
    return t;
  }

 private:
  static constexpr const char* DAT = "/cola.dat";
  static constexpr const char* TMP = "/cola.tmp";
  static constexpr const char* PTR = "/cola.ptr";
  size_t limite_;
  uint32_t primero_ = 0, siguienteSeq_ = 0;
  size_t pendientes_ = 0, posPrimero_ = 0;
  uint32_t descartados_ = 0, truncados_ = 0;

  // Lee el registro de la posición pos y comprueba su CRC.
  bool leer(size_t pos, Registro& r, size_t& largo) {
    File f = LittleFS.open(DAT, "r");
    if (!f || !f.seek(pos)) {
      return false;
    }
    uint8_t cab[CABECERA];
    bool ok = f.read(cab, CABECERA) == CABECERA && cab[0] == MAGIA;
    uint16_t lc = 0;
    if (ok) {
      memcpy(&r.seq, cab + 1, 4);
      memcpy(&lc, cab + 6, 2);
      largo = CABECERA + cab[5] + lc + 1;
      ok = pos + largo <= f.size();
    }
    if (ok) {
      uint8_t buf[256];
      f.read(buf, cab[5]);
      uint8_t crc = crc8(cab + 1, CABECERA - 1);
      crc = crc8(buf, cab[5], crc);
      r.tema = String((const char*)buf, cab[5]);
      r.carga = "";
      for (uint16_t i = 0; i < lc; i++) {
        uint8_t c = f.read();
        crc = crc8(&c, 1, crc);
        r.carga += (char)c;
      }
      ok = f.read() == crc;
    }
    f.close();
    return ok;
  }

  // Copia los pendientes válidos (hasta fin) a un archivo nuevo.
  void compactar(size_t fin) {
    File nuevo = LittleFS.open(TMP, "w");
    size_t pos = posPrimero_;
    size_t escritos = 0;
    Registro r;
    size_t largo;
    File viejo = LittleFS.open(DAT, "r");
    while (pos < fin && leer(pos, r, largo)) {
      viejo.seek(pos);
      for (size_t i = 0; i < largo; i++) {
        nuevo.write(viejo.read());
      }
      escritos++;
      pos += largo;
    }
    viejo.close();
    nuevo.close();
    LittleFS.rename(TMP, DAT);      // littlefs: rename sustituye
    posPrimero_ = 0;
    pendientes_ = escritos;
  }

  uint32_t leerPtr() {
    File f = LittleFS.open(PTR, "r");
    uint8_t b[5];
    uint32_t seq = 0;
    if (f && f.read(b, 5) == 5 && crc8(b, 4) == b[4]) {
      memcpy(&seq, b, 4);
    }
    f.close();
    return seq;
  }

  void escribirPtr(uint32_t seq) {
    uint8_t b[5];
    memcpy(b, &seq, 4);
    b[4] = crc8(b, 4);
    File f = LittleFS.open("/cola.ptr.tmp", "w");
    f.write(b, 5);
    f.close();
    LittleFS.rename("/cola.ptr.tmp", PTR);
  }
};
