// Capítulo 80 — NVS cifrado y provisión de secretos por el puerto
// serie. Los secretos van a la partición «nvs_cif», cifrada con
// XTS-AES; las claves XTS, a «nvs_keys». La orden DEMO guarda el
// mismo texto en el NVS normal y en el cifrado y busca sus bytes en
// la flash en bruto. NO escribe eFuse: solo lee el estado.
#include <Arduino.h>
#include <Preferences.h>
#include <esp_flash_encrypt.h>
#include <esp_partition.h>
#include <esp_secure_boot.h>
#include <nvs.h>
#include <nvs_flash.h>
#include "provision.h"

static nvs_handle_t secretos;
static const char* MUESTRA = "clave-de-prueba-1234";  // solo DEMO

// Claves XTS: se leen de nvs_keys; la primera vez se generan. Sin
// cifrado de flash, nvs_keys queda EN CLARO: ver el capítulo.
static bool abrirNvsCifrado() {
  const esp_partition_t* llaves = esp_partition_find_first(
      ESP_PARTITION_TYPE_DATA, ESP_PARTITION_SUBTYPE_DATA_NVS_KEYS,
      nullptr);
  if (!llaves) return false;
  Serial.printf("nvs_keys en 0x%lx, marca encrypted = %d\n",
                (unsigned long)llaves->address, llaves->encrypted);
  nvs_sec_cfg_t cfg;
  esp_err_t e = nvs_flash_read_security_cfg(llaves, &cfg);
  if (e == ESP_ERR_NVS_KEYS_NOT_INITIALIZED) {
    Serial.println("Primera vez: genero las claves XTS");
    e = nvs_flash_generate_keys(llaves, &cfg);
  }
  if (e != ESP_OK) {
    Serial.printf("Claves: %s\n", esp_err_to_name(e));
    return false;
  }
  e = nvs_flash_secure_init_partition("nvs_cif", &cfg);
  memset(&cfg, 0, sizeof cfg);           // no dejarlas en la pila
  if (e == ESP_OK)
    e = nvs_open_from_partition("nvs_cif", "secretos", NVS_READWRITE,
                                &secretos);
  if (e != ESP_OK) Serial.printf("nvs_cif: %s\n", esp_err_to_name(e));
  return e == ESP_OK;
}

// ¿Aparecen estos bytes, tal cual, en la partición? (lectura cruda)
static bool aparece(const char* etiqueta, const uint8_t* aguja,
                    size_t n) {
  const esp_partition_t* p = esp_partition_find_first(
      ESP_PARTITION_TYPE_DATA, ESP_PARTITION_SUBTYPE_ANY, etiqueta);
  static uint8_t bloque[4096 + 64];
  for (size_t ofs = 0; p && ofs < p->size; ofs += 4096) {
    const size_t leer = min<size_t>(4096 + n, p->size - ofs);
    if (esp_partition_read(p, ofs, bloque, leer) != ESP_OK) break;
    for (size_t i = 0; i + n <= leer; i++)
      if (!memcmp(bloque + i, aguja, n)) return true;
  }
  return false;
}

static void demo() {
  Preferences normal;                     // NVS por defecto, en claro
  normal.begin("demo");
  normal.putString("muestra", MUESTRA);
  normal.end();
  nvs_set_str(secretos, "muestra", MUESTRA);
  nvs_commit(secretos);
  const auto* a = (const uint8_t*)MUESTRA;
  const size_t n = strlen(MUESTRA);
  Serial.printf("En «nvs» (normal):     %s\n",
                aparece("nvs", a, n) ? "SE LEE EN CLARO"
                                     : "no aparece");
  Serial.printf("En «nvs_cif» (cifrado): %s\n",
                aparece("nvs_cif", a, n) ? "SE LEE EN CLARO"
                                         : "no aparece");
  char leido[32] = {};
  size_t m = sizeof leido;
  nvs_get_str(secretos, "muestra", leido, &m);
  Serial.printf("Leído con la API: %s\n", leido);
}

static void estado() {
  Serial.printf("Arranque seguro: %s\n",
                esp_secure_boot_enabled() ? "activado" : "desactivado");
  Serial.printf("Cifrado de flash: %s\n",
                esp_flash_encryption_enabled() ? "activado"
                                               : "desactivado");
}

static void ejecutar(const Orden& o) {
  esp_err_t e = ESP_OK;
  size_t n = 0;
  switch (o.tipo) {
    case TipoOrden::PON:   // binario: vale cualquier byte
      e = nvs_set_blob(secretos, o.clave, o.valor, o.n);
      if (e == ESP_OK) e = nvs_commit(secretos);
      Serial.printf("PON %s: %s (%u B)\n", o.clave, esp_err_to_name(e),
                    (unsigned)o.n);
      break;
    case TipoOrden::LEE:   // nunca se imprime el secreto, solo si está
      e = nvs_get_blob(secretos, o.clave, nullptr, &n);
      Serial.printf("LEE %s: %s\n", o.clave,
                    e == ESP_OK ? "existe" : esp_err_to_name(e));
      if (e == ESP_OK) Serial.printf("  %u B\n", (unsigned)n);
      break;
    case TipoOrden::BORRA:
      e = nvs_erase_key(secretos, o.clave);
      if (e == ESP_OK) e = nvs_commit(secretos);
      Serial.printf("BORRA %s: %s\n", o.clave, esp_err_to_name(e));
      break;
    case TipoOrden::DEMO: demo(); break;
    case TipoOrden::ESTADO: estado(); break;
    case TipoOrden::ERROR: Serial.printf("ERROR %s\n", o.error); break;
    case TipoOrden::NADA: break;
  }
}

void setup() {
  Serial.begin(115200);
  delay(2000);                           // tiempo para abrir el monitor
  estado();
  if (!abrirNvsCifrado()) Serial.println("Sin NVS cifrado");
  Serial.println("Listo: PON, LEE, BORRA, DEMO, ESTADO");
}

void loop() {
  static char linea[2 * VALOR_MAX + 32];
  static size_t n = 0;
  while (Serial.available()) {
    const char c = Serial.read();
    if (c == '\n') {
      linea[n] = 0;
      Orden o;
      interpretar(linea, o);
      ejecutar(o);
      n = 0;
    } else if (n < sizeof linea - 1) {
      linea[n++] = c;
    }
  }
  delay(5);
}
