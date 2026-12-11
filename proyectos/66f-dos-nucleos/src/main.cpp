// Capítulo 66, proyecto 66f: captura en un núcleo y compresión JPEG
// con envío en el otro. La cámara entrega escala de grises sin
// comprimir; la tarea de captura (núcleo 1) la copia a uno de dos
// búferes propios; el servidor del stream (núcleo 0) la comprime con
// fmt2jpg y la envía. Con DOS_NUCLEOS = false todo va al núcleo 0.
#include <Arduino.h>
#include "esp_http_server.h"
#include "img_converters.h"
#if __has_include("secretos.h")
#include "secretos.h"
#else
#include "secretos.ejemplo.h"
#endif
#include "placa_camara.h"
#include "red.h"

constexpr bool DOS_NUCLEOS = true;
#if CONFIG_IDF_TARGET_ESP32
constexpr framesize_t TAMANO = FRAMESIZE_QVGA;   // 320 x 240
#else
constexpr framesize_t TAMANO = FRAMESIZE_VGA;    // 640 x 480
#endif
constexpr int CALIDAD = 80;                      // fmt2jpg: 1-100

struct Imagen {
  uint8_t* pixeles;
  size_t largo, ancho, alto;
};
Imagen imagenes[2];
QueueHandle_t libres, llenas;            // índices 0 y 1
volatile uint32_t capturadas = 0, enviadas = 0;
volatile uint32_t usCaptura = 0, usCompresion = 0, usEnvio = 0;

// Núcleo 1: fotograma de la cámara -> búfer libre -> cola «llenas».
void tareaCaptura(void*) {
  int i;
  while (true) {
    xQueueReceive(libres, &i, portMAX_DELAY);
    int64_t t0 = esp_timer_get_time();
    camera_fb_t* fb = esp_camera_fb_get();
    if (!fb) {
      xQueueSend(libres, &i, 0);
      continue;
    }
    memcpy(imagenes[i].pixeles, fb->buf, fb->len);
    imagenes[i].largo = fb->len;
    imagenes[i].ancho = fb->width;
    imagenes[i].alto = fb->height;
    esp_camera_fb_return(fb);
    usCaptura = esp_timer_get_time() - t0;
    capturadas = capturadas + 1;
    xQueueSend(llenas, &i, portMAX_DELAY);
  }
}

// Escribe en el socket los trozos que va produciendo el compresor.
size_t alTrozo(void* arg, size_t, const void* datos, size_t largo) {
  httpd_req_t* req = (httpd_req_t*)arg;
  return httpd_resp_send_chunk(req, (const char*)datos, largo) == ESP_OK
             ? largo : 0;
}

// Núcleo 0 (tarea del servidor): comprime y envía cada fotograma.
esp_err_t stream(httpd_req_t* req) {
  httpd_resp_set_type(req,
                      "multipart/x-mixed-replace;boundary=fotograma");
  int i;
  while (true) {
    xQueueReceive(llenas, &i, portMAX_DELAY);
    int64_t t0 = esp_timer_get_time();
    uint8_t* jpg = nullptr;
    size_t largoJpg = 0;
    bool ok = fmt2jpg(imagenes[i].pixeles, imagenes[i].largo,
                      imagenes[i].ancho, imagenes[i].alto,
                      PIXFORMAT_GRAYSCALE, CALIDAD, &jpg, &largoJpg);
    xQueueSend(libres, &i, 0);           // el búfer ya se puede reusar
    int64_t t1 = esp_timer_get_time();
    if (!ok) {
      continue;
    }
    char cab[80];
    int n = snprintf(cab, sizeof cab,
                     "\r\n--fotograma\r\nContent-Type: image/jpeg"
                     "\r\nContent-Length: %u\r\n\r\n", largoJpg);
    esp_err_t r = httpd_resp_send_chunk(req, cab, n);
    if (r == ESP_OK) {
      bool entero = alTrozo(req, 0, jpg, largoJpg) == largoJpg;
      r = entero ? ESP_OK : ESP_FAIL;
    }
    free(jpg);
    usCompresion = t1 - t0;
    usEnvio = esp_timer_get_time() - t1;
    enviadas = enviadas + 1;
    if (r != ESP_OK) {
      return r;
    }
  }
}

void iniciarServidor() {
  httpd_handle_t servidor = nullptr;
  httpd_config_t c = HTTPD_DEFAULT_CONFIG();
  c.core_id = 0;                       // compresión y envío: núcleo 0
  c.stack_size = 8192;                    // fmt2jpg necesita pila
  if (httpd_start(&servidor, &c) == ESP_OK) {
    httpd_uri_t u = {"/stream", HTTP_GET, stream, nullptr};
    httpd_register_uri_handler(servidor, &u);
  }
}

void setup() {
  Serial.begin(115200);
  if (iniciarCamara(PIXFORMAT_GRAYSCALE, TAMANO, 2) != ESP_OK) {
    return;
  }
  camera_fb_t* fb = esp_camera_fb_get();  // para conocer el tamaño
  size_t bytes = fb ? fb->len : 0;
  if (fb) {
    esp_camera_fb_return(fb);
  }
  libres = xQueueCreate(2, sizeof(int));
  llenas = xQueueCreate(2, sizeof(int));
  for (int i = 0; i < 2; i++) {
    imagenes[i].pixeles = (uint8_t*)ps_malloc(bytes);
    xQueueSend(libres, &i, 0);
  }
  xTaskCreatePinnedToCore(tareaCaptura, "captura", 4096, nullptr, 5,
                          nullptr, DOS_NUCLEOS ? 1 : 0);
  red::iniciar(WIFI_SSID, WIFI_CLAVE);
  Serial.printf("Fotograma de %u bytes; %s\n", bytes,
                DOS_NUCLEOS ? "dos núcleos" : "un núcleo");
}

void loop() {
  static bool servidor = false;
  static uint32_t ultimo = 0, capAnt = 0, envAnt = 0;
  if (red::mantener() && !servidor) {
    iniciarServidor();
    servidor = true;
    Serial.printf("Stream: http://%s/stream\n",
                  WiFi.localIP().toString().c_str());
  }
  if (millis() - ultimo >= 5000) {        // informe cada 5 s
    ultimo = millis();
    Serial.printf("captura %.1f fps (%lu us) | compresión %lu us, "
                  "envío %lu us, %.1f fps\n",
                  (capturadas - capAnt) / 5.0f,
                  (unsigned long)usCaptura,
                  (unsigned long)usCompresion, (unsigned long)usEnvio,
                  (enviadas - envAnt) / 5.0f);
    capAnt = capturadas;
    envAnt = enviadas;
  }
  delay(20);
}
