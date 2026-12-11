// Reconocedor de gestos de un dedo: toque, pulsación larga,
// arrastre y deslizamientos. C++ puro: se prueba en el PC contra
// python/tactil/gestos.py (misma máquina de estados).
#pragma once
#include <cstdint>
#include <cstdlib>

enum Gesto : uint8_t { NADA, TOQUE, LARGA, ARRASTRE,
                       IZQUIERDA, DERECHA, ARRIBA, ABAJO };

constexpr uint32_t SOLTAR_MS = 40;   // antirrebote al levantar
constexpr int MOVER_PX = 10;         // más que esto: ya no es toque
constexpr uint32_t LARGA_MS = 600;   // quieto este tiempo: larga
constexpr int DESLIZA_PX = 40;       // recorrido mínimo
constexpr float DESLIZA_PX_MS = 0.3f;  // velocidad media mínima

struct Gestos {
  uint8_t estado = 0;  // 0 libre, 1 tocando, 2 esperando soltar
  uint32_t t0 = 0, tUltimo = 0;
  int x0 = 0, y0 = 0, x = 0, y = 0;
  bool movido = false, largaDada = false;

  Gesto alSoltar() const {
    const int dx = x - x0, dy = y - y0;
    const uint32_t d = tUltimo > t0 ? tUltimo - t0 : 1;
    if (!movido) return largaDada ? NADA : TOQUE;
    if (std::abs(dx) >= std::abs(dy)) {
      if (std::abs(dx) >= DESLIZA_PX &&
          std::abs(dx) >= DESLIZA_PX_MS * d)
        return dx > 0 ? DERECHA : IZQUIERDA;
    } else if (std::abs(dy) >= DESLIZA_PX &&
               std::abs(dy) >= DESLIZA_PX_MS * d) {
      return dy > 0 ? ABAJO : ARRIBA;
    }
    return NADA;
  }

  // Una muestra cada pocos ms: instante, contacto y posición.
  Gesto actualizar(uint32_t t, bool tocando, int px, int py) {
    if (estado == 0) {
      if (tocando) {
        estado = 1; t0 = tUltimo = t;
        x0 = x = px; y0 = y = py;
        movido = largaDada = false;
      }
      return NADA;
    }
    if (tocando) {
      estado = 1; x = px; y = py; tUltimo = t;
      if (!movido && (std::abs(px - x0) > MOVER_PX ||
                      std::abs(py - y0) > MOVER_PX))
        movido = true;
      if (movido) return ARRASTRE;
      if (!largaDada && t - t0 >= LARGA_MS) {
        largaDada = true;
        return LARGA;
      }
      return NADA;
    }
    if (estado == 1) { estado = 2; return NADA; }
    if (t - tUltimo < SOLTAR_MS) return NADA;
    estado = 0;
    return alSoltar();
  }
};
