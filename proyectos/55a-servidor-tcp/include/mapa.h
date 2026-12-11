// Mapa de registros del ESP32 esclavo (capítulo 54, tabla del mapa).
// Copia de proyectos/54b-esclavo-sensores/include/mapa.h.
// Lo usan el esclavo RTU (54b) y el servidor TCP (55a): la imagen de
// proceso es la misma, solo cambia el transporte. Las mismas
// direcciones están en python/modbus/mapas.py (ESP32_ESCLAVO).
//   Bobinas (01, 05, 15)   0 relé 1          1 relé 2
//   Entradas (02)          0 pulsador (1 = pulsado)
//   Lectura (04)           0-1 segundos encendido (palabra alta 1.º)
//                          2 tensión del ADC en mV
//                          3 peticiones atendidas
//                          4 temperatura del chip en décimas de °C
//   Retención (03, 06, 16) 0 periodo de muestreo, 100-10000 ms
//                          1 umbral de alarma en mV
#pragma once
#include <ModbusServer.h>

namespace mapa {

constexpr uint16_t N_BOBINAS = 2, N_ENTRADAS = 1;
constexpr uint16_t N_LECTURA = 5, N_RETENCION = 2;
constexpr uint16_t PERIODO_MIN = 100, PERIODO_MAX = 10000;

inline bool bobinas[N_BOBINAS] = {false, false};
inline bool entradas[N_ENTRADAS] = {false};
inline uint16_t lectura[N_LECTURA] = {0};
inline uint16_t retencion[N_RETENCION] = {1000, 2000};

// Comprueba que [dir, dir + n) cabe en una tabla de tam elementos
inline bool dentro(uint16_t dir, uint16_t n, uint16_t tam) {
  return n >= 1 && uint32_t(dir) + n <= tam;
}

// Respuesta de excepción con el mismo esclavo y función
inline ModbusMessage error(const ModbusMessage& m, Modbus::Error e) {
  ModbusMessage r;
  r.setError(m.getServerID(), m.getFunctionCode(), e);
  return r;
}

// 01 y 02: bits empaquetados, el primero en el bit 0 del primer byte
inline ModbusMessage leerBits(ModbusMessage m) {
  uint16_t dir, n;
  m.get(2, dir);
  m.get(4, n);
  const bool bob = m.getFunctionCode() == READ_COIL;
  const bool* t = bob ? bobinas : entradas;
  if (!dentro(dir, n, bob ? N_BOBINAS : N_ENTRADAS))
    return error(m, ILLEGAL_DATA_ADDRESS);
  ModbusMessage r;
  uint8_t byte = 0;
  r.add(m.getServerID(), m.getFunctionCode(), uint8_t((n + 7) / 8));
  for (uint16_t i = 0; i < n; i++) byte |= t[dir + i] << (i % 8);
  r.add(byte);                            // n <= 2: cabe en un byte
  return r;
}

// 03 y 04: registros de 16 bits, byte alto primero
inline ModbusMessage leerRegistros(ModbusMessage m) {
  uint16_t dir, n;
  m.get(2, dir);
  m.get(4, n);
  const bool ret = m.getFunctionCode() == READ_HOLD_REGISTER;
  const uint16_t* t = ret ? retencion : lectura;
  if (!dentro(dir, n, ret ? N_RETENCION : N_LECTURA))
    return error(m, ILLEGAL_DATA_ADDRESS);
  ModbusMessage r;
  r.add(m.getServerID(), m.getFunctionCode(), uint8_t(n * 2));
  for (uint16_t i = 0; i < n; i++) r.add(t[dir + i]);
  return r;
}

// 05: 0xFF00 enciende y 0x0000 apaga; cualquier otro valor es ilegal
inline ModbusMessage escribirBobina(ModbusMessage m) {
  uint16_t dir, v;
  m.get(2, dir);
  m.get(4, v);
  if (!dentro(dir, 1, N_BOBINAS))
    return error(m, ILLEGAL_DATA_ADDRESS);
  if (v != 0xFF00 && v != 0x0000) return error(m, ILLEGAL_DATA_VALUE);
  bobinas[dir] = v == 0xFF00;
  return ECHO_RESPONSE;                   // la respuesta es un eco
}

// Valida un valor de retención antes de aceptarlo
inline bool valido(uint16_t dir, uint16_t v) {
  return dir != 0 || (v >= PERIODO_MIN && v <= PERIODO_MAX);
}

// 06: un registro de retención
inline ModbusMessage escribirRegistro(ModbusMessage m) {
  uint16_t dir, v;
  m.get(2, dir);
  m.get(4, v);
  if (!dentro(dir, 1, N_RETENCION))
    return error(m, ILLEGAL_DATA_ADDRESS);
  if (!valido(dir, v)) return error(m, ILLEGAL_DATA_VALUE);
  retencion[dir] = v;
  return ECHO_RESPONSE;
}

// 16: varios registros; o todos válidos, o ninguno se escribe
inline ModbusMessage escribirRegistros(ModbusMessage m) {
  uint16_t dir, n, v;
  m.get(2, dir);
  m.get(4, n);
  if (!dentro(dir, n, N_RETENCION))
    return error(m, ILLEGAL_DATA_ADDRESS);
  for (uint16_t i = 0; i < n; i++) {
    m.get(7 + 2 * i, v);
    if (!valido(dir + i, v)) return error(m, ILLEGAL_DATA_VALUE);
  }
  for (uint16_t i = 0; i < n; i++)
    m.get(7 + 2 * i, retencion[dir + i]);
  ModbusMessage r;
  r.add(m.getServerID(), m.getFunctionCode(), dir, n);
  return r;
}

// Registra las funciones de la tabla para la dirección del esclavo
inline void registrar(ModbusServer& s, uint8_t id) {
  s.registerWorker(id, READ_COIL, leerBits);
  s.registerWorker(id, READ_DISCR_INPUT, leerBits);
  s.registerWorker(id, READ_HOLD_REGISTER, leerRegistros);
  s.registerWorker(id, READ_INPUT_REGISTER, leerRegistros);
  s.registerWorker(id, WRITE_COIL, escribirBobina);
  s.registerWorker(id, WRITE_HOLD_REGISTER, escribirRegistro);
  s.registerWorker(id, WRITE_MULT_REGISTERS, escribirRegistros);
}

}  // namespace mapa
