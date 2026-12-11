// Capítulo 55c — Pasarela Modbus TCP -> RTU en una placa con Ethernet.
// Escucha en el puerto 502; cada petición TCP se convierte en una
// trama RTU (include/modbus_trama.h), sale por RS-485, y la respuesta
// vuelve al cliente con su mismo identificador de transacción. El bus
// es semidúplex: una petición cada vez; las demás esperan en el búfer
// TCP de su cliente. Sin respuesta en el plazo: excepción 0x0B.
// Sin delay(): el bus se atiende con millis(); solo readBytes()
// puede esperar, 20 ms como mucho, al resto de una ADU partida.
#include <Arduino.h>
#include <ETH.h>
#include "modbus_trama.h"

#if defined(ARDUINO_WT32_ETH01)
// Variante wt32-eth01: RXD2 = 5, TXD2 = 17 e IO33 «485_EN»
constexpr int PIN_RX = 5, PIN_TX = 17, PIN_DE = 33;
#else
// Olimex ESP32-POE: RX1 = 36 y TX1 = 4 (variante); DE en el GPIO33
constexpr int PIN_RX = 36, PIN_TX = 4, PIN_DE = 33;
#endif

constexpr uint32_t BAUDIOS = 19200;
constexpr uint32_t PLAZO_MS = 300;      // espera máxima de respuesta
constexpr uint32_t GIRO_MS = 150;       // tras una difusión (100-200)
constexpr int MAX_CLIENTES = 4;
NetworkServer servidor(502);
NetworkClient clientes[MAX_CLIENTES];

enum class Estado { LIBRE, ESPERANDO };
Estado estado = Estado::LIBRE;
int quien = -1;                          // cliente que espera
uint8_t peticion[modbus::MAX_TCP];
size_t largoPeticion = 0;
uint8_t rtu[modbus::MAX_RTU + 2];
size_t nRtu = 0;
uint32_t tEnvio = 0, tUltimoByte = 0;
uint32_t atendidas = 0, sinRespuesta = 0;

// Acepta clientes nuevos en los huecos libres
void aceptar() {
  NetworkClient nuevo = servidor.accept();
  if (!nuevo) return;
  for (auto& c : clientes) {
    if (!c.connected()) {
      c = nuevo;
      c.setNoDelay(true);
      c.setTimeout(20);                  // ms para readBytes()
      Serial.printf("Cliente %s\n", c.remoteIP().toString().c_str());
      return;
    }
  }
  nuevo.stop();                          // no caben más
}

// Si un cliente tiene una ADU TCP completa, la lee y la envía al bus
void tomarPeticion() {
  for (int i = 0; i < MAX_CLIENTES; i++) {
    NetworkClient& c = clientes[i];
    if (!c.connected() || c.available() < 7) continue;
    uint8_t cab[6];
    c.read(cab, 6);
    const size_t lon = (cab[4] << 8) | cab[5];
    if (lon < 2 || lon > modbus::MAX_TCP - 6) { c.stop(); continue; }
    memcpy(peticion, cab, 6);
    if (c.readBytes(peticion + 6, lon) != lon) { c.stop(); continue; }
    largoPeticion = 6 + lon;
    uint16_t tid;
    uint8_t uid;
    const int n =
        modbus::mbapARtu(peticion, largoPeticion, rtu, tid, uid);
    if (n < 0) { c.stop(); continue; }
    if (uid > 247) {                     // no es una dirección RTU
      uint8_t ex[9];
      c.write(ex, modbus::respuestaPasarela(peticion, largoPeticion,
                                            nullptr, 0, ex));
      continue;
    }
    while (Serial1.available()) Serial1.read();  // restos del bus
    Serial1.write(rtu, n);               // la UART sube y baja DE
    nRtu = 0;
    quien = i;
    tEnvio = tUltimoByte = millis();
    estado = Estado::ESPERANDO;
    return;
  }
}

// Recoge la respuesta; termina por longitud o por plazo
void recogerRespuesta() {
  while (Serial1.available() && nRtu < sizeof rtu) {
    rtu[nRtu++] = Serial1.read();
    tUltimoByte = millis();
  }
  const int esperado = modbus::longitudRespuesta(rtu, nRtu);
  const bool completa = esperado > 0 && int(nRtu) >= esperado;
  const bool difusion = peticion[6] == 0;
  if (difusion) {                        // nadie contesta: solo esperar
    if (millis() - tEnvio < GIRO_MS) return;
  } else if (!completa && millis() - tEnvio < PLAZO_MS) return;
  uint8_t salida[modbus::MAX_TCP];
  const int n = modbus::respuestaPasarela(
      peticion, largoPeticion, completa ? rtu : nullptr,
      completa ? esperado : 0, salida);
  if (!difusion && n > 0 && clientes[quien].connected())
    clientes[quien].write(salida, n);
  (completa || difusion) ? atendidas++ : sinRespuesta++;
  estado = Estado::LIBRE;
}

void setup() {
  Serial.begin(115200);
  Serial1.begin(BAUDIOS, SERIAL_8E1, PIN_RX, PIN_TX);
  Serial1.setPins(-1, -1, -1, PIN_DE);
  Serial1.setMode(UART_MODE_RS485_HALF_DUPLEX);
  Network.onEvent([](arduino_event_id_t ev, arduino_event_info_t) {
    if (ev == ARDUINO_EVENT_ETH_GOT_IP)
      Serial.printf("Pasarela en %s:502\n",
                    ETH.localIP().toString().c_str());
  });
  ETH.begin();
  servidor.begin();
  servidor.setNoDelay(true);
}

void loop() {
  static uint32_t ultimoInforme = 0;
  aceptar();
  if (estado == Estado::LIBRE) tomarPeticion();
  else recogerRespuesta();
  if (millis() - ultimoInforme >= 30000) {
    ultimoInforme = millis();
    Serial.printf("Atendidas %lu, sin respuesta %lu\n",
                  (unsigned long)atendidas,
                  (unsigned long)sinRespuesta);
  }
}
