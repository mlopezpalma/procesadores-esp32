// Capítulo 18, proyecto b — Ethernet por RMII con un PHY LAN8720.
// Solo el ESP32 (y el P4) tienen MAC Ethernet. La MAC del chip habla
// con el PHY por RMII: 2 bits por ciclo de un reloj de 50 MHz en cada
// sentido, más MDC/MDIO para leer y escribir sus registros. Los pines
// de datos RMII son fijos en el ESP32 (ETH.h): TX_EN 21, TXD0 19,
// TXD1 22, RXD0 25, RXD1 26, CRS_DV 27. El reloj de 50 MHz llega del
// oscilador del módulo por GPIO0.
#include <Arduino.h>
#include <ETH.h>

constexpr int PHY_DIR = 0;        // dirección MDIO del PHY (0 o 1)
constexpr int PIN_MDC = 23;       // reloj de gestión
constexpr int PIN_MDIO = 18;      // datos de gestión
constexpr int PIN_POWER = 4;      // habilita el oscilador de 50 MHz
                                  // (-1 si tu módulo no lo permite)

static volatile bool conIP = false;

static void alEvento(arduino_event_id_t ev) {
  switch (ev) {
    case ARDUINO_EVENT_ETH_CONNECTED:
      Serial.printf("Enlace: %u Mbit/s, %s dúplex, PHY en %lu\n",
                    ETH.linkSpeed(),
                    ETH.fullDuplex() ? "completo" : "semi",
                    (unsigned long)ETH.phyAddr());
      break;
    case ARDUINO_EVENT_ETH_GOT_IP:
      Serial.printf("IP %s  MAC %s\n",
                    ETH.localIP().toString().c_str(),
                    ETH.macAddress().c_str());
      conIP = true;
      break;
    case ARDUINO_EVENT_ETH_DISCONNECTED:
      Serial.println("Enlace caído");
      conIP = false;
      break;
    default:
      break;
  }
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  Network.onEvent(alEvento);
  // GPIO0 es pin de arranque: el oscilador debe estar parado durante
  // el reinicio y se enciende aquí, con PIN_POWER, ya arrancado
  if (!ETH.begin(ETH_PHY_LAN8720, PHY_DIR, PIN_MDC, PIN_MDIO,
                 PIN_POWER, ETH_CLOCK_GPIO0_IN)) {
    Serial.println("ETH.begin falló: revisa el reloj y MDC/MDIO");
  }
}

void loop() {
  static uint32_t ultimo = 0;
  if (conIP && millis() - ultimo >= 10000) {
    ultimo = millis();
    Serial.printf("[%lu s] IP %s, enlace %u Mbit/s\n",
                  (unsigned long)(millis() / 1000),
                  ETH.localIP().toString().c_str(), ETH.linkSpeed());
  }
}
