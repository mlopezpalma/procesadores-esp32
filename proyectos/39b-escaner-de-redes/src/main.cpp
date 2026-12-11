// Escáner de redes WiFi: SSID, canal, RSSI y seguridad, y una tabla
// de ocupación por canal que tiene en cuenta el solapamiento.
#include <Arduino.h>
#include <WiFi.h>

constexpr int CANALES = 13;          // Europa: canales 1 a 13
constexpr int VECINOS = 4;           // a ±4 canales hay solapamiento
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
// fracción de solape de dos rectángulos de 22 MHz separados 5 MHz
// por canal (1 en el mismo canal, 0 a partir de 5 canales).
float solape(int c, int k) {
  int d = abs(c - k);
  return d > VECINOS ? 0.0f : 1.0f - 5.0f * d / 22.0f;
}

// Se llama cuando el escaneo asíncrono ha terminado con n redes.
void mostrar(int n) {
  Serial.printf("%d redes\n", n);
  Serial.println(" n  canal  RSSI  seguridad   SSID");
  float carga[CANALES + 1] = {0};
  for (int i = 0; i < n; i++) {
    int c = WiFi.channel(i);
    int rssi = WiFi.RSSI(i);
    Serial.printf("%2d  %5d  %4d  %-10s  %s\n", i + 1, c, rssi,
                  seguridad(WiFi.encryptionType(i)),
                  WiFi.SSID(i).length() ? WiFi.SSID(i).c_str()
                                        : "(oculta)");
    // Una red fuerte molesta más: se pondera con su potencia en mW
    float mw = powf(10.0f, rssi / 10.0f);
    for (int k = 1; k <= CANALES; k++) {
      if (c >= 1 && c <= CANALES) carga[k] += mw * solape(c, k);
    }
  }
  Serial.println("canal  interferencia (dBm equivalentes)");
  int mejor = 1;
  for (int k = 1; k <= CANALES; k++) {
    float dbm = carga[k] > 0 ? 10.0f * log10f(carga[k]) : -100.0f;
    Serial.printf("%5d  %6.1f\n", k, dbm);
    if ((k == 1 || k == 6 || k == 11) && carga[k] < carga[mejor]) {
      mejor = k;
    }
  }
  Serial.printf("Canal recomendado entre 1, 6 y 11: %d\n", mejor);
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
