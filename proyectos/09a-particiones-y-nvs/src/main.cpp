// Capítulo 9, proyecto a — Particiones, NVS y escritura directa.
// 1) Lista la tabla de particiones grabada (particiones.csv).
// 2) Cuenta los arranques con Preferences (NVS) y guarda un ajuste.
// 3) Escribe un registro binario en la partición «registro» con la
//    API esp_partition, respetando que la flash se borra por sectores.
#include <Arduino.h>
#include <Preferences.h>
#include <esp_partition.h>
#include <nvs.h>

Preferences prefs;

static void listarParticiones() {
  Serial.println("Nombre      tipo subtipo  desplaz.    tamaño");
  for (auto tipo : {ESP_PARTITION_TYPE_APP, ESP_PARTITION_TYPE_DATA}) {
    esp_partition_iterator_t it = esp_partition_find(
        tipo, ESP_PARTITION_SUBTYPE_ANY, nullptr);
    for (; it; it = esp_partition_next(it)) {
      const esp_partition_t* p = esp_partition_get(it);
      Serial.printf("%-11s %4d   0x%02x  0x%06lx  %6lu KB\n", p->label,
                    p->type, p->subtype, (unsigned long)p->address,
                    (unsigned long)(p->size / 1024));
    }
    esp_partition_iterator_release(it);
  }
}

static void usarNvs() {
  prefs.begin("cap09", false);              // espacio de nombres
  uint32_t arranques = prefs.getUInt("arranques", 0) + 1;
  prefs.putUInt("arranques", arranques);    // NVS no reescribe iguales
  float ganancia = prefs.getFloat("ganancia", 1.0f);
  if (arranques == 1) prefs.putFloat("ganancia", 1.234f);
  prefs.end();
  Serial.printf("Arranque número %lu; ganancia guardada %.3f\n",
                (unsigned long)arranques, ganancia);
  nvs_stats_t st;
  if (nvs_get_stats(nullptr, &st) == ESP_OK) {
    Serial.printf("NVS: %u entradas usadas de %u, %u libres\n",
                  (unsigned)st.used_entries, (unsigned)st.total_entries,
                  (unsigned)st.free_entries);
  }
}

// Registro de 16 bytes: así caben 256 en cada sector de 4 KB.
struct Registro {
  uint32_t arranque, milis;
  float temperatura;
  uint32_t marca;  // 0xCAFE0009 si el registro es válido
};

static void escribirRegistro() {
  const esp_partition_t* p = esp_partition_find_first(
      ESP_PARTITION_TYPE_DATA, ESP_PARTITION_SUBTYPE_ANY, "registro");
  if (!p) {
    Serial.println("No hay partición «registro»: revisa el .csv");
    return;
  }
  // Busca el primer hueco libre: la flash borrada se lee como 0xFF.
  uint32_t n = 0;
  Registro r;
  const uint32_t capacidad = p->size / sizeof(Registro);
  for (; n < capacidad; n++) {
    esp_partition_read(p, n * sizeof r, &r, sizeof r);
    if (r.marca == 0xFFFFFFFF) break;
  }
  if (n == capacidad) {  // llena: se borra entera y se empieza
    esp_partition_erase_range(p, 0, p->size);
    n = 0;
  }
  r = {n, uint32_t(millis()), 21.5f + n * 0.1f, 0xCAFE0009};
  esp_partition_write(p, n * sizeof r, &r, sizeof r);
  Serial.printf("Registro %lu escrito en 0x%06lx (de %lu posibles)\n",
                (unsigned long)n, (unsigned long)(p->address + n * 16),
                (unsigned long)capacidad);
}

void setup() {
  Serial.begin(115200);
  delay(1500);
  Serial.printf("\n%s, flash de %lu KB\n", ESP.getChipModel(),
                (unsigned long)(ESP.getFlashChipSize() / 1024));
  listarParticiones();
  usarNvs();
  escribirRegistro();
  Serial.println("Pulsa RESET para ver cómo crecen los contadores.");
}

void loop() {
  delay(1000);
}
