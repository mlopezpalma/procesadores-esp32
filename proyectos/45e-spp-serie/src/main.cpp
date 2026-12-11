// Capítulo 45e — Puerto serie por Bluetooth clásico (perfil SPP).
// El ESP32 aparece como «Fabrica-SPP». Lo que llega por Bluetooth se
// escribe en el monitor serie y al revés: un puente transparente.
// Además entiende dos órdenes que llegan por Bluetooth:
//   led 1 / led 0   enciende o apaga el LED
//   t               contesta con la temperatura del chip
// Emparejamiento con SSP «Just Works» (sin PIN), como un auricular.
#include <Arduino.h>
#include <BluetoothSerial.h>

#if !defined(CONFIG_BT_SPP_ENABLED)
#error "SPP solo existe en el ESP32 clásico (Bluetooth BR/EDR)"
#endif

constexpr int PIN_LED = 18;  // LED con 330 ohm a GND (como en 45b)
constexpr char NOMBRE[] = "Fabrica-SPP";

BluetoothSerial bt;
String linea;  // orden que llega por Bluetooth, hasta el '\n'

void atenderOrden(const String& orden) {
  if (orden == "led 1" || orden == "led 0") {
    digitalWrite(PIN_LED, orden.endsWith("1") ? HIGH : LOW);
    bt.printf("ok %s\r\n", orden.c_str());
  } else if (orden == "t") {
    bt.printf("t = %.1f C\r\n", temperatureRead());
  }
}

// Avisos de la pila SPP: quién se conecta y quién se va.
void alEventoSpp(esp_spp_cb_event_t evento, esp_spp_cb_param_t* p) {
  if (evento == ESP_SPP_SRV_OPEN_EVT) {
    Serial.println("[SPP] cliente conectado");
  } else if (evento == ESP_SPP_CLOSE_EVT) {
    Serial.println("[SPP] cliente desconectado");
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED, OUTPUT);
  bt.register_callback(alEventoSpp);
  if (!bt.begin(NOMBRE)) {
    Serial.println("No arranca Bluetooth");
    return;
  }
  Serial.printf("Visible como %s, dirección %s\n", NOMBRE,
                bt.getBtAddressString().c_str());
}

void loop() {
  // Monitor serie -> Bluetooth.
  while (Serial.available()) bt.write(Serial.read());
  // Bluetooth -> monitor serie, y órdenes línea a línea.
  while (bt.available()) {
    const char c = bt.read();
    Serial.write(c);
    if (c == '\n') {
      linea.trim();  // quita '\r' y espacios
      atenderOrden(linea);
      linea = "";
    } else if (linea.length() < 64) {
      linea += c;
    }
  }
}
