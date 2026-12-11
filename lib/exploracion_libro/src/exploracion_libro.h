// exploracion_libro.h — piezas del ciclo de exploración de un
// autómata (capítulos 7 y 8): filtros de entradas digitales y
// analógicas, temporizador a la conexión, umbral con histéresis y
// estadística del ciclo. Sin Arduino: también se compila con g++ en
// el PC (repo/python/tests/test_exploracion.py lo comprueba).
#pragma once
#include <stdint.h>

namespace plc {

// --- Filtros de entradas digitales (una lectura por ciclo) --------

// Cambia de estado cuando llegan N lecturas seguidas distintas del
// estado actual. Una lectura igual al estado reinicia la cuenta.
template <uint8_t N>
struct FiltroIguales {
  bool estado = false;
  uint8_t cuenta = 0;
  bool paso(bool x) {
    if (x == estado) {
      cuenta = 0;
    } else if (++cuenta >= N) {
      estado = x;
      cuenta = 0;
    }
    return estado;
  }
};

// Voto por mayoría de las últimas W = 2k+1 lecturas: la salida es el
// valor que tienen al menos k+1 de ellas.
template <uint8_t W>
struct FiltroMayoria {
  static_assert(W % 2 == 1 && W <= 31, "W impar y como mucho 31");
  uint32_t historia = 0;  // bit 0: la lectura más reciente
  bool paso(bool x) {
    historia = ((historia << 1) | (x ? 1u : 0u)) & ((1u << W) - 1u);
    return __builtin_popcount(historia) > W / 2;
  }
};

// Integrador: un contador que sube con cada 1 y baja con cada 0,
// saturado entre 0 y MAXIMO. La salida pasa a 1 al llegar a ALTO y
// vuelve a 0 al bajar a BAJO (histéresis).
template <uint8_t MAXIMO, uint8_t ALTO, uint8_t BAJO>
struct FiltroIntegrador {
  static_assert(BAJO < ALTO && ALTO <= MAXIMO, "BAJO < ALTO <= MAXIMO");
  uint8_t cuenta = 0;
  bool estado = false;
  bool paso(bool x) {
    if (x && cuenta < MAXIMO) cuenta++;
    if (!x && cuenta > 0) cuenta--;
    if (cuenta >= ALTO) estado = true;
    if (cuenta <= BAJO) estado = false;
    return estado;
  }
};

// --- Filtros de entradas analógicas (códigos de 0 a 4095) ---------

// Media de las últimas M lecturas. Con M potencia de 2, la división
// es un desplazamiento.
template <uint8_t M>
struct MediaMovil {
  uint16_t ventana[M] = {};
  uint32_t suma = 0;
  uint8_t i = 0;
  void inicia(uint16_t x) {
    for (auto& v : ventana) v = x;
    suma = uint32_t(x) * M;
  }
  uint16_t paso(uint16_t x) {
    suma = suma - ventana[i] + x;  // entra x, sale la más antigua
    ventana[i] = x;
    i = (i + 1) % M;
    return uint16_t(suma / M);
  }
};

// Filtro exponencial de primer orden: y += (x - y) / 2^S. Guarda
// y·2^S para no perder los S bits de fracción. alfa = 1/2^S.
template <uint8_t S>
struct Exponencial {
  uint32_t acumulado = 0;  // y · 2^S
  void inicia(uint16_t x) { acumulado = uint32_t(x) << S; }
  uint16_t paso(uint16_t x) {
    acumulado = acumulado - (acumulado >> S) + x;
    return uint16_t(acumulado >> S);
  }
};

// --- Bloques de la lógica -----------------------------------------

// Temporizador a la conexión (TON de los autómatas): la salida se
// activa cuando la entrada lleva pt llamadas seguidas activa, y se
// desactiva en cuanto la entrada cae.
struct Ton {
  uint32_t pt;      // tiempo preseleccionado, en llamadas
  uint32_t et = 0;  // tiempo transcurrido, en llamadas
  bool paso(bool entrada) {
    if (!entrada) {
      et = 0;
      return false;
    }
    if (et < pt) et++;
    return et >= pt;
  }
};

// Comparador con histéresis: se activa en alto y se desactiva en
// bajo; entre los dos umbrales conserva el estado anterior.
struct Histeresis {
  uint16_t alto, bajo;
  bool estado = false;
  bool paso(uint16_t x) {
    if (x >= alto) estado = true;
    if (x <= bajo) estado = false;
    return estado;
  }
};

// --- Estadística del ciclo ----------------------------------------

// Duración media y máxima del ciclo, peor desviación del periodo
// entre dos comienzos (jitter) y ciclos desbordados.
struct EstadisticaCiclo {
  uint32_t ciclos = 0;
  uint64_t sumaDuracion = 0;  // µs
  uint32_t maxDuracion = 0;   // µs
  uint32_t peorJitter = 0;    // µs
  uint32_t desbordes = 0;     // ciclos que no acabaron a tiempo
  uint32_t ticsPerdidos = 0;  // avisos del temporizador sin ciclo
  void anota(int64_t intervalo, int64_t duracion, uint32_t periodo,
             bool desbordado, uint32_t perdidos) {
    ciclos++;
    sumaDuracion += uint64_t(duracion);
    if (uint32_t(duracion) > maxDuracion) maxDuracion = duracion;
    int64_t d = intervalo - int64_t(periodo);
    uint32_t j = uint32_t(d < 0 ? -d : d);
    if (j > peorJitter) peorJitter = j;
    if (desbordado) desbordes++;
    ticsPerdidos += perdidos;
  }
};

}  // namespace plc
