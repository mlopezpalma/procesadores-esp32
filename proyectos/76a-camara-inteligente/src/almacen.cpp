// almacen.cpp — tarea del núcleo 0 que convierte cada foto a JPEG,
// la guarda en /eventos/AAAAMMDD/ de la microSD, la publica por MQTT
// y la deja como «última foto» para la web. Cada hora borra las
// carpetas con más de DIAS_MAX días (retencion.h).
#include "almacen.h"
#include <FS.h>       // aquí, para que PlatformIO encuentre las
#include <SD.h>       // bibliotecas que usa tarjeta_sd.h (66a)
#include <SD_MMC.h>
#include <SPI.h>
#include "avisos.h"
#include "compartido.h"
#include "img_converters.h"
#include "retencion.h"
#include "tarjeta_sd.h"

namespace almacen {

constexpr int CALIDAD = 80;             // fmt2jpg: 1-100
constexpr int DIAS_MAX = 7;             // menos que el mes de la ley
constexpr uint32_t CADA_PURGA_MS = 3600UL * 1000;

static fs::FS* tarjeta = nullptr;
static SemaphoreHandle_t cerrojo;       // protege «ultima»
static uint8_t* ultima = nullptr;
static size_t largoUltima = 0;

static float libreMb() {
#if defined(SD_POR_SPI)
  return (SD.totalBytes() - SD.usedBytes()) / 1048576.0f;
#else
  return (SD_MMC.totalBytes() - SD_MMC.usedBytes()) / 1048576.0f;
#endif
}

static void guardar(const Foto& f, const uint8_t* jpg, size_t n) {
  if (!tarjeta || f.t == 0) return;     // sin hora no hay caducidad:
  time_t t = f.t;                       // no se guarda
  struct tm h;
  localtime_r(&t, &h);
  char dir[24], ruta[64];
  strftime(dir, sizeof dir, "/eventos/%Y%m%d", &h);
  tarjeta->mkdir("/eventos");
  tarjeta->mkdir(dir);
  int k = snprintf(ruta, sizeof ruta, "%s/", dir);
  k += strftime(ruta + k, sizeof ruta - k, "%H%M%S", &h);
  snprintf(ruta + k, sizeof ruta - k, "-e%lu-%d.jpg",
           (unsigned long)f.evento, f.numero);
  File a = tarjeta->open(ruta, FILE_WRITE);
  const bool ok = a && a.write(jpg, n) == n;
  a.close();
  Serial.printf("%s: %u bytes %s\n", ruta, n, ok ? "" : "(ERROR)");
}

static void purgar() {
  const uint32_t ahora = ahoraUtc();
  if (!tarjeta || ahora == 0) return;
  time_t t = ahora;
  struct tm h;
  localtime_r(&t, &h);
  const int32_t hoy = vigilancia::diasDesdeCivil(
      h.tm_year + 1900, h.tm_mon + 1, h.tm_mday);
  File raiz = tarjeta->open("/eventos");
  if (!raiz || !raiz.isDirectory()) return;
  for (File d = raiz.openNextFile(); d; d = raiz.openNextFile()) {
    String nombre = d.name(), ruta = d.path();
    const bool borrar = d.isDirectory() &&
        vigilancia::caducada(nombre.c_str(), hoy, DIAS_MAX);
    if (borrar) {
      for (File a = d.openNextFile(); a; a = d.openNextFile()) {
        String r = a.path();
        a.close();
        tarjeta->remove(r);
      }
    }
    d.close();
    if (borrar) {
      tarjeta->rmdir(ruta);
      Serial.printf("Caducada: %s\n", ruta.c_str());
    }
  }
  estado.sdLibreMb = libreMb();
}

static void tareaAlmacen(void*) {
  uint32_t ultimaPurga = 0;
  int i;
  for (;;) {
    if (millis() - ultimaPurga > CADA_PURGA_MS || ultimaPurga == 0) {
      ultimaPurga = millis();
      purgar();
    }
    if (xQueueReceive(fotosLlenas, &i, pdMS_TO_TICKS(10000)) != pdTRUE)
      continue;
    const Foto f = fotos[i];            // copia de los datos
    uint8_t* jpg = nullptr;
    size_t n = 0;
    const bool ok = fmt2jpg(f.pixeles, ANCHO * ALTO, ANCHO, ALTO,
                            PIXFORMAT_GRAYSCALE, CALIDAD, &jpg, &n);
    xQueueSend(fotosLibres, &i, 0);     // el búfer ya se puede reusar
    if (!ok) continue;
    guardar(f, jpg, n);
    avisos::publicarFoto(jpg, n);
    xSemaphoreTake(cerrojo, portMAX_DELAY);
    free(ultima);                       // la anterior ya no sirve
    ultima = jpg;
    largoUltima = n;
    xSemaphoreGive(cerrojo);
  }
}

size_t copiarUltima(uint8_t** jpg) {
  size_t n = 0;
  *jpg = nullptr;
  xSemaphoreTake(cerrojo, portMAX_DELAY);
  if (ultima && (*jpg = (uint8_t*)ps_malloc(largoUltima))) {
    memcpy(*jpg, ultima, largoUltima);
    n = largoUltima;
  }
  xSemaphoreGive(cerrojo);
  return n;
}

bool iniciar() {
  cerrojo = xSemaphoreCreateMutex();
  tarjeta = montarSD();
  if (tarjeta) estado.sdLibreMb = libreMb();
  xTaskCreatePinnedToCore(tareaAlmacen, "almacen", 8192, nullptr, 3,
                          nullptr, 0);
  return tarjeta != nullptr;
}

}  // namespace almacen
