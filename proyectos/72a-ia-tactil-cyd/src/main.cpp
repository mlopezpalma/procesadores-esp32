// Capítulo 72a — p17 corregido. Las líneas «CORREGIDO» son los
// cambios respecto a ia-original/main.cpp, el código de la IA.
// Pantalla ILI9341 (320x240) con LovyanGFX en SPI2 y tactil XPT2046
// en VSPI, leido sin biblioteca. Calibracion con tres cruces y
// transformacion afin resuelta por Cramer, guardada en Preferences.
// Reconoce toque, pulsacion larga y deslizamiento.

#include <Arduino.h>
#include <Preferences.h>
#include <SPI.h>
#define LGFX_USE_V1
#include <LovyanGFX.hpp>

// Pines de la pantalla (SPI2).
constexpr int PIN_LCD_SCK = 14;
constexpr int PIN_LCD_MOSI = 13;
constexpr int PIN_LCD_MISO = 12;
constexpr int PIN_LCD_DC = 2;
constexpr int PIN_LCD_CS = 15;
constexpr int PIN_LCD_LUZ = 21;

// Pines del tactil (VSPI).
constexpr int PIN_T_CLK = 25;
constexpr int PIN_T_MOSI = 32;
constexpr int PIN_T_MISO = 39;
constexpr int PIN_T_CS = 33;
constexpr int PIN_T_IRQ = 36;

// Parametros del gesto.
constexpr uint32_t PULSACION_LARGA_MS = 600;
constexpr int DESLIZAMIENTO_PX = 40;
constexpr float VELOCIDAD_MIN_PX_MS = 0.3f;
constexpr uint32_t ANTIRREBOTE_MS = 40;
constexpr int ORDENES_MEDIANA = 5;
constexpr uint32_t FRECUENCIA_TACTIL = 1000000;

class LCD : public lgfx::LGFX_Device {
  lgfx::Panel_ILI9341 panel;
  lgfx::Bus_SPI bus;
  lgfx::Light_PWM luz;

 public:
  LCD() {
    {
      auto cfg = bus.config();
      cfg.spi_host = SPI2_HOST;
      cfg.pin_sclk = PIN_LCD_SCK;
      cfg.pin_mosi = PIN_LCD_MOSI;
      cfg.pin_miso = PIN_LCD_MISO;
      cfg.pin_dc = PIN_LCD_DC;
      bus.config(cfg);
      panel.setBus(&bus);
    }
    {
      auto cfg = panel.config();
      cfg.pin_cs = PIN_LCD_CS;
      cfg.panel_width = 240;
      cfg.panel_height = 320;
      panel.config(cfg);
    }
    {
      auto cfg = luz.config();
      cfg.pin_bl = PIN_LCD_LUZ;
      luz.config(cfg);
      panel.setLight(&luz);
    }
    setPanel(&panel);
  }
};

LCD pantalla;
SPIClass vspi(VSPI);
Preferences prefs;

// Coeficientes de la transformacion afin: x' = a*X + b*Y + c,
// y' = d*X + e*Y + f.
float A = 1, B = 0, C = 0, D = 0, E = 1, F = 0;
bool calibrado = false;

// Lectura cruda del XPT2046: orden y 5 conversiones con mediana.
uint16_t leer_canal(uint8_t orden) {
  uint16_t v[ORDENES_MEDIANA];
  for (int i = 0; i < ORDENES_MEDIANA; i++) {
    vspi.beginTransaction(SPISettings(FRECUENCIA_TACTIL, MSBFIRST,
                                      SPI_MODE0));
    digitalWrite(PIN_T_CS, LOW);
    vspi.transfer(orden);
    uint8_t alto = vspi.transfer(0);
    uint8_t bajo = vspi.transfer(0);
    digitalWrite(PIN_T_CS, HIGH);
    vspi.endTransaction();
    v[i] = (((uint16_t)alto << 8) | bajo) >> 3;
  }
  // Mediana de 5 por ordenacion simple.
  for (int i = 0; i < ORDENES_MEDIANA - 1; i++)
    for (int j = i + 1; j < ORDENES_MEDIANA; j++)
      if (v[j] < v[i]) {
        uint16_t t = v[i];
        v[i] = v[j];
        v[j] = t;
      }
  return v[ORDENES_MEDIANA / 2];
}

// Lee X e Y en crudo (Z1/Z2, la presión, no se usa).
void leer_crudo(uint16_t &x, uint16_t &y) {
  x = leer_canal(0xD0);
  y = leer_canal(0x90);
}

// Resuelve un sistema 3x3 por Cramer.
bool resolver_cramer(const double m[3][3], const double b[3],
                     double r[3]) {
  auto det3 = [](const double a[3][3]) {
    return a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1]) -
           a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0]) +
           a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0]);
  };
  double det = det3(m);
  if (fabs(det) < 1e-9) return false;
  for (int col = 0; col < 3; col++) {
    double t[3][3];
    for (int i = 0; i < 3; i++)
      for (int j = 0; j < 3; j++)
        t[i][j] = (j == col) ? b[i] : m[i][j];
    r[col] = det3(t) / det;
  }
  return true;
}

// Calcula A..F a partir de tres pares (crudo, pantalla).
bool calcular_afin(const uint16_t cx[3], const uint16_t cy[3],
                   const int px[3], const int py[3]) {
  double m[3][3], bx[3], by[3], sx[3], sy[3];
  for (int i = 0; i < 3; i++) {
    m[i][0] = cx[i];
    m[i][1] = cy[i];
    m[i][2] = 1;
    bx[i] = px[i];
    by[i] = py[i];
  }
  if (!resolver_cramer(m, bx, sx)) return false;
  if (!resolver_cramer(m, by, sy)) return false;
  A = sx[0]; B = sx[1]; C = sx[2];
  D = sy[0]; E = sy[1]; F = sy[2];
  return true;
}

// Aplica la transformacion afin: crudo -> pantalla.
void a_pantalla(uint16_t cx, uint16_t cy, int &px, int &py) {
  px = (int)(A * cx + B * cy + C);
  py = (int)(D * cx + E * cy + F);
}

// Calibracion con tres cruces.
// CORREGIDO (no lo ve el compilador): el original ponía las cruces
// en (10 %, 10 %), (50 %, 50 %) y (90 %, 90 %), sobre la diagonal.
// Tres puntos alineados no fijan una transformación afín: el
// determinante es casi 0 y Cramer falla o da coeficientes absurdos.
// Se usan tres puntos que forman un triángulo grande.
void calibrar() {
  const int px[3] = {32, 288, 160};   // 10 %, 90 %, 50 % del ancho
  const int py[3] = {24, 120, 216};   // 10 %, 50 %, 90 % del alto
  uint16_t cx[3], cy[3];
  for (int i = 0; i < 3; i++) {
    pantalla.fillScreen(TFT_BLACK);
    pantalla.drawLine(px[i] - 10, py[i], px[i] + 10, py[i],
                      TFT_WHITE);
    pantalla.drawLine(px[i], py[i] - 10, px[i], py[i] + 10,
                      TFT_WHITE);
    while (digitalRead(PIN_T_IRQ) == HIGH) delay(5);
    leer_crudo(cx[i], cy[i]);
    while (digitalRead(PIN_T_IRQ) == LOW) delay(5);
  }
  if (calcular_afin(cx, cy, px, py)) {
    prefs.begin("tactil", false);
    prefs.putFloat("A", A); prefs.putFloat("B", B);
    prefs.putFloat("C", C); prefs.putFloat("D", D);
    prefs.putFloat("E", E); prefs.putFloat("F", F);
    prefs.end();
    calibrado = true;
  }
}

void cargar_calibracion() {
  prefs.begin("tactil", true);
  if (prefs.isKey("A")) {
    A = prefs.getFloat("A"); B = prefs.getFloat("B");
    C = prefs.getFloat("C"); D = prefs.getFloat("D");
    E = prefs.getFloat("E"); F = prefs.getFloat("F");
    calibrado = true;
  }
  prefs.end();
}

// Maquina de gestos: toque, pulsacion larga y deslizamiento.
enum class Gesto { Ninguno, Toque, Larga, Deslizar };
bool tocando = false;
uint32_t inicio_ms = 0;
uint32_t ultimo_cambio_ms = 0;
// CORREGIDO: «y0» (y «y1», «j0», «j1») ya existe en math.h: es la
// función de Bessel de segunda especie. Se cambia el nombre.
int x_ini = 0, y_ini = 0;   // donde empezó el toque
int x_fin = 0, y_fin = 0;   // último punto leído
bool larga_emitida = false;

Gesto detectar() {
  uint16_t cx, cy;
  bool toca = digitalRead(PIN_T_IRQ) == LOW;
  uint32_t ahora = millis();
  if (toca) {
    leer_crudo(cx, cy);
    int px, py;
    if (calibrado) a_pantalla(cx, cy, px, py);
    else { px = cx; py = cy; }
    if (!tocando) {
      tocando = true;
      inicio_ms = ahora;
      x_ini = px; y_ini = py;
      larga_emitida = false;
      ultimo_cambio_ms = ahora;
      return Gesto::Ninguno;
    }
    x_fin = px; y_fin = py;
    if (!larga_emitida && ahora - inicio_ms >= PULSACION_LARGA_MS) {
      larga_emitida = true;
      return Gesto::Larga;
    }
    return Gesto::Ninguno;
  }
  if (tocando) {
    tocando = false;
    if (ahora - ultimo_cambio_ms < ANTIRREBOTE_MS)
      return Gesto::Ninguno;
    // CORREGIDO: el original declaraba Gesto::Deslizar y nunca lo
    // devolvía. Deslizar = 40 px o más a 0,3 px/ms o más.
    float d = hypotf(x_fin - x_ini, y_fin - y_ini);
    float t = max<uint32_t>(1, ahora - inicio_ms);
    if (d >= DESLIZAMIENTO_PX && d / t >= VELOCIDAD_MIN_PX_MS)
      return Gesto::Deslizar;
    return larga_emitida ? Gesto::Ninguno : Gesto::Toque;
  }
  return Gesto::Ninguno;
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_T_IRQ, INPUT);
  pinMode(PIN_T_CS, OUTPUT);
  digitalWrite(PIN_T_CS, HIGH);
  vspi.begin(PIN_T_CLK, PIN_T_MISO, PIN_T_MOSI, PIN_T_CS);

  pantalla.init();
  pantalla.setRotation(1);
  pantalla.fillScreen(TFT_BLACK);

  cargar_calibracion();
  if (!calibrado) calibrar();
}

void loop() {
  Gesto g = detectar();
  switch (g) {
    case Gesto::Toque:
      Serial.println("Toque");
      break;
    case Gesto::Larga:
      Serial.println("Pulsacion larga");
      break;
    case Gesto::Deslizar:
      Serial.println("Deslizamiento");
      break;
    default:
      break;
  }
  delay(5);
}
