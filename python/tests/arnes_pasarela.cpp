// Arnés de PC para test_modbus.py: pasa tramas por modbus_trama.h
// (proyecto 55c) y escribe el resultado en hexadecimal, una línea por
// orden. Órdenes por la entrada estándar, una por línea:
//   C <hex>              CRC-16/MODBUS de los bytes
//   R <hex tcp>          petición TCP -> trama RTU (o "error")
//   P <hex tcp> <hex|->  respuesta de la pasarela ("-" = sin respuesta)
//   L <hex>              longitud esperada de la respuesta RTU
#include <cstdio>
#include <cstring>
#include <string>
#include <vector>
#include "modbus_trama.h"

static std::vector<uint8_t> deHex(const std::string& s) {
  std::vector<uint8_t> v;
  for (size_t i = 0; i + 1 < s.size(); i += 2)
    v.push_back(uint8_t(std::stoul(s.substr(i, 2), nullptr, 16)));
  return v;
}

static void imprimir(const uint8_t* p, int n) {
  if (n < 0) { std::printf("error\n"); return; }
  for (int i = 0; i < n; i++) std::printf("%02x", p[i]);
  std::printf("\n");
}

int main() {
  char orden[4], a[1024], b[1024];
  while (std::scanf("%3s %1023s", orden, a) == 2) {
    std::vector<uint8_t> x = deHex(a);
    uint8_t out[modbus::MAX_TCP + 4];
    if (!std::strcmp(orden, "C")) {
      std::printf("%04x\n", modbus::crc16(x.data(), x.size()));
    } else if (!std::strcmp(orden, "R")) {
      uint16_t tid; uint8_t uid;
      imprimir(out, modbus::mbapARtu(x.data(), x.size(), out, tid, uid));
    } else if (!std::strcmp(orden, "L")) {
      std::printf("%d\n", modbus::longitudRespuesta(x.data(), x.size()));
    } else if (!std::strcmp(orden, "P")) {
      if (std::scanf("%1023s", b) != 1) return 1;
      std::vector<uint8_t> y = deHex(b);
      const bool nada = !std::strcmp(b, "-");
      imprimir(out, modbus::respuestaPasarela(
          x.data(), x.size(), nada ? nullptr : y.data(),
          nada ? 0 : y.size(), out));
    }
  }
  return 0;
}
