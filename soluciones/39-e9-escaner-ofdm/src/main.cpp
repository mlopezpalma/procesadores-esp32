// Solución del ejercicio 39.9: el escáner calcula la interferencia
// con dos modelos de anchura (22 MHz, DSSS; 16,25 MHz, OFDM) y
// recomienda canal en los dos planes: 1/6/11 y 1/5/9/13.
#include <Arduino.h>
#include <WiFi.h>

constexpr int CANALES = 13;          // Europa: canales 1 a 13
constexpr uint32_t PERIODO_MS = 15000;

const char* seguridad(wifi_auth_mode_t m) {
  switch (m) {
    case WIFI_AUTH_OPEN: return "abierta";
    case WIFI_AUTH_WEP: return "WEP";
    case WIFI_AUTH_WPA_PSK: return "WPA";
    case WIFI_AUTH_WPA2_PSK: return "WPA2";
    case WIFI_AUTH_WPA_WPA2_PSK: return "WPA/WPA2";
    case WIFI_AUTH_WPA2_ENTERPRISE: return "WPA2-Ent";
    case WIFI_AUTH_WPA3_PSK: return "WPA3";
    case WIFI_AUTH_WPA2_WPA3_PSK: return "WPA2/WPA3";
    case WIFI_AUTH_OWE: return "OWE";
    default: return "otra";
  }
}

// Peso de la interferencia de un AP en el canal c sobre el canal k:
// fracción de solape de dos rectángulos de anchura «ancho» (MHz)
// separados 5 MHz por canal (1 en el mismo canal).
float solape(int c, int k, float ancho) {
  float f = 1.0f - 5.0f * abs(c - k) / ancho;
  return f > 0 ? f : 0.0f;
}

// Canal menos cargado de una lista.
int mejorDe(const float* carga, const int* lista, int n) {
  int mejor = lista[0];
  for (int i = 1; i < n; i++) {
    if (carga[lista[i]] < carga[mejor]) mejor = lista[i];
  }
  return mejor;
}

// Se llama cuando el escaneo asíncrono ha terminado con n redes.
void mostrar(int n) {
  Serial.printf("%d redes\n", n);
  Serial.println(" n  canal  RSSI  seguridad   SSID");
  float dsss[CANALES + 1] = {0}, ofdm[CANALES + 1] = {0};
  for (int i = 0; i < n; i++) {
    int c = WiFi.channel(i);
    int rssi = WiFi.RSSI(i);
    Serial.printf("%2d  %5d  %4d  %-10s  %s\n", i + 1, c, rssi,
                  seguridad(WiFi.encryptionType(i)),
                  WiFi.SSID(i).length() ? WiFi.SSID(i).c_str()
                                        : "(oculta)");
    // Una red fuerte molesta más: se pondera con su potencia en mW
    float mw = powf(10.0f, rssi / 10.0f);
    for (int k = 1; c >= 1 && c <= CANALES && k <= CANALES; k++) {
      dsss[k] += mw * solape(c, k, 22.0f);
      ofdm[k] += mw * solape(c, k, 16.25f);
    }
  }
  Serial.println("canal  DSSS (dBm)  OFDM (dBm)");
  for (int k = 1; k <= CANALES; k++) {
    Serial.printf("%5d  %10.1f  %10.1f\n", k,
                  dsss[k] > 0 ? 10.0f * log10f(dsss[k]) : -100.0f,
                  ofdm[k] > 0 ? 10.0f * log10f(ofdm[k]) : -100.0f);
  }
  const int plan3[] = {1, 6, 11}, plan4[] = {1, 5, 9, 13};
  Serial.printf("Plan 1/6/11 (DSSS): canal %d\n",
                mejorDe(dsss, plan3, 3));
  Serial.printf("Plan 1/5/9/13 (OFDM): canal %d\n",
                mejorDe(ofdm, plan4, 4));
  WiFi.scanDelete();
}

void setup() {
  Serial.begin(115200);
  delay(1000);
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
}

void loop() {
  static uint32_t ultimo = 0;
  static bool enCurso = false;
  if (!enCurso && (ultimo == 0 || millis() - ultimo > PERIODO_MS)) {
    ultimo = millis();
    Serial.println("\nEscaneando...");
    WiFi.scanNetworks(true, true);     // asíncrono, con ocultas
    enCurso = true;
  }
  if (enCurso) {
    int n = WiFi.scanComplete();       // -1: sigue; -2: fallo
    if (n >= 0) {
      Serial.printf("escaneo: %lu ms\n", millis() - ultimo);
      mostrar(n);
      enCurso = false;
    } else if (n == WIFI_SCAN_FAILED) {
      Serial.println("fallo del escaneo");
      enCurso = false;
    }
  }
}
