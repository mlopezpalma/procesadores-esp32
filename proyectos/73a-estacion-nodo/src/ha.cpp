// Descubrimiento «por dispositivo» (capítulo de MQTT avanzado): un
// solo mensaje retenido declara los siete sensores. Es la misma
// carga que python/estacion/descubrimiento.py; una prueba compara
// las dos tablas. Sin testamento: cada sensor caduca (expire_after)
// si no llega un dato en tres periodos.
#include "ha.h"

#include <ArduinoJson.h>

#include "config.h"

struct SensorHa {
  const char* clave;    // la del JSON de libro/<placa>/meteo
  const char* nombre;
  const char* clase;    // device_class de Home Assistant
  const char* unidad;
};

constexpr SensorHa SENSORES[] = {
    {"t", "Temperatura", "temperature", "°C"},
    {"hr", "Humedad", "humidity", "%"},
    {"p", "Presión", "atmospheric_pressure", "hPa"},
    {"co2", "CO2", "carbon_dioxide", "ppm"},
    {"lux", "Luz", "illuminance", "lx"},
    {"vbat", "Batería", "voltage", "V"},
    {"rssi", "Señal WiFi", "signal_strength", "dBm"},
};

String ha::tema(const String& placa) {
  return "homeassistant/device/meteo_" + placa + "/config";
}

String ha::carga(const String& placa) {
  JsonDocument d;
  const String uid = "meteo_" + placa;
  JsonObject dev = d["device"].to<JsonObject>();
  dev["identifiers"].add(uid);
  dev["name"] = "Estación meteorológica";
  dev["manufacturer"] = "Libro ESP32";
  dev["model"] = "Estación 73a";
  dev["sw_version"] = VERSION;
  d["origin"]["name"] = "libro-esp32";
  d["origin"]["sw_version"] = VERSION;
  d["qos"] = 1;
  JsonObject comps = d["components"].to<JsonObject>();
  for (const SensorHa& s : SENSORES) {
    JsonObject c = comps[s.clave].to<JsonObject>();
    c["platform"] = "sensor";
    c["unique_id"] = uid + "_" + s.clave;
    c["name"] = s.nombre;
    c["device_class"] = s.clase;
    c["unit_of_measurement"] = s.unidad;
    c["state_class"] = "measurement";
    c["state_topic"] = "libro/" + placa + "/meteo";
    c["expire_after"] = 3 * PERIODO_S;
    c["value_template"] = String("{{ value_json.") + s.clave + " }}";
  }
  String texto;
  serializeJson(d, texto);
  return texto;
}
