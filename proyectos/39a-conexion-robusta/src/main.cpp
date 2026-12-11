// Conexión WiFi robusta: eventos, reconexión con espera exponencial,
// IP fija opcional, nombre placa.local (mDNS) y hora de Madrid (NTP).
#include <Arduino.h>
#include <WiFi.h>
#include <ESPmDNS.h>
#include <esp_wifi.h>
#include <time.h>
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif

constexpr const char* NOMBRE = "placa";        // placa.local
// Zona horaria POSIX de Europe/Madrid (tzdata 2026c):
constexpr const char* TZ_MADRID = "CET-1CEST,M3.5.0,M10.5.0/3";
constexpr uint32_t ESPERA_MIN_MS = 500;       // primer reintento
constexpr uint32_t ESPERA_MAX_MS = 60000;     // techo de la espera
constexpr uint32_t PLAZO_CONEXION_MS = 15000; // sin IP: se reintenta

enum class Estado { Parado, Conectando, Conectado, Esperando };
volatile Estado estado = Estado::Parado;
volatile uint8_t ultimoMotivo = 0;   // motivo de la desconexión
uint32_t espera = ESPERA_MIN_MS;     // espera actual
uint32_t marca = 0;                  // inicio del estado actual
uint32_t intentos = 0;
bool serviciosListos = false;

const char* nombreEstado(Estado e) {
  switch (e) {
    case Estado::Parado: return "PARADO";
    case Estado::Conectando: return "CONECTANDO";
    case Estado::Conectado: return "CONECTADO";
    default: return "ESPERANDO";
  }
}

// Los eventos llegan desde la tarea del sistema: aquí solo se anota.
void alEvento(arduino_event_id_t ev, arduino_event_info_t info) {
  switch (ev) {
    case ARDUINO_EVENT_WIFI_STA_GOT_IP:
      estado = Estado::Conectado;
      break;
    case ARDUINO_EVENT_WIFI_STA_DISCONNECTED:
      ultimoMotivo = info.wifi_sta_disconnected.reason;
      if (estado != Estado::Esperando) estado = Estado::Esperando;
      break;
    default:
      break;
  }
}

void conectar() {
  intentos++;
  Serial.printf("[%lu ms] intento %lu\n", millis(), intentos);
  WiFi.begin(WIFI_SSID, WIFI_CLAVE);
  estado = Estado::Conectando;
  marca = millis();
}

// Espera exponencial con un ±20 % de azar para que muchas placas
// no reintenten todas a la vez tras un corte del router.
uint32_t siguienteEspera() {
  uint32_t e = espera;
  espera = min<uint32_t>(espera * 2, ESPERA_MAX_MS);
  int32_t azar = (int32_t)(e / 5);
  return e + random(-azar, azar + 1);
}

void arrancarServicios() {
  if (serviciosListos) return;
  if (MDNS.begin(NOMBRE)) {
    MDNS.addService("http", "tcp", 80);
    Serial.printf("mDNS: %s.local\n", NOMBRE);
  }
  configTzTime(TZ_MADRID, "es.pool.ntp.org", "pool.ntp.org");
  serviciosListos = true;
}

void informe() {
  wifi_ap_record_t ap;
  if (esp_wifi_sta_get_ap_info(&ap) != ESP_OK) return;
  Serial.printf("IP %s  canal %u  RSSI %d dBm  BSSID %s\n",
                WiFi.localIP().toString().c_str(), ap.primary,
                ap.rssi, WiFi.BSSIDstr().c_str());
  Serial.printf("modo: %s%s%s%s\n", ap.phy_11b ? "b" : "",
                ap.phy_11g ? "g" : "", ap.phy_11n ? "n" : "",
#if CONFIG_SOC_WIFI_HE_SUPPORT
                ap.phy_11ax ? "ax" : "");
#else
                "");
#endif
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  WiFi.onEvent(alEvento);
  WiFi.mode(WIFI_STA);
  WiFi.setHostname(NOMBRE);
  WiFi.setAutoReconnect(false);         // la reconexión es nuestra
  WiFi.setMinSecurity(WIFI_AUTH_WPA2_PSK);
  if (USAR_IP_FIJA) {
    WiFi.config(IPAddress(IP_FIJA), IPAddress(PUERTA),
                IPAddress(MASCARA), IPAddress(DNS1));
  }
  conectar();
}

void loop() {
  static Estado anterior = Estado::Parado;
  static uint32_t pausa = 0, ultimoInforme = 0;
  Estado e = estado;
  if (e != anterior) {
    Serial.printf("[%lu ms] %s -> %s", millis(), nombreEstado(anterior),
                  nombreEstado(e));
    if (e == Estado::Esperando)
      Serial.printf(" (motivo %u)", ultimoMotivo);
    Serial.println();
    if (e == Estado::Conectado) {
      espera = ESPERA_MIN_MS;           // éxito: se reinicia la espera
      informe();
      arrancarServicios();
    }
    if (e == Estado::Esperando) {
      pausa = siguienteEspera();
      marca = millis();
      Serial.printf("reintento en %lu ms\n", pausa);
    }
    anterior = e;
  }
  if (e == Estado::Conectando && millis() - marca > PLAZO_CONEXION_MS) {
    estado = Estado::Esperando;         // ni IP ni desconexión: plazo
  }
  if (e == Estado::Esperando && millis() - marca > pausa) conectar();
  if (e == Estado::Conectado && millis() - ultimoInforme > 10000) {
    ultimoInforme = millis();
    struct tm t;
    if (getLocalTime(&t, 10)) {
      char hora[32];
      strftime(hora, sizeof hora, "%Y-%m-%d %H:%M:%S %Z", &t);
      Serial.printf("%s  RSSI %d dBm\n", hora, WiFi.RSSI());
    }
  }
}
