// 49a — Consola de OpenThread por el puerto serie.
// Arranca la pila sin red (begin(false)) y deja que escribas tú los
// comandos de la CLI de OpenThread: dataset, thread start, state,
// ipaddr, ping, udp... Lista: https://openthread.io/reference/cli
#include <Arduino.h>
#include "OThreadCLI.h"

void setup() {
  Serial.begin(115200);
  OThread.begin(false);       // false: no reanuda la red guardada
  OThreadCLI.begin();         // capa de la CLI, después de la pila
  Serial.println("CLI de OpenThread lista: escribe 'help'.");
  OThreadCLI.startConsole(Serial);  // tarea que lee Serial y responde
}

void loop() {
  // Todo ocurre en la tarea de la consola y en la de OpenThread.
}
