// Funciones comunes de los proyectos Matter del capítulo 50:
// elegir el transporte, poner nombre al nodo y mostrar los códigos
// de puesta en marcha. Se llaman en este orden en setup():
//   elegirRed();  endpoints.begin();  identidad();  Matter.begin();
#pragma once
#include <Matter.h>

// Transporte. Debe ir ANTES de crear cualquier endpoint.
inline void elegirRed() {
#if defined(RED_MATTER_THREAD)
  // ESP32-C6: Thread en lugar de WiFi en el endpoint 0. El H2 solo
  // tiene Thread y no necesita elegir; S3 y C3 solo tienen WiFi.
  Matter.selectNetwork(MATTER_NETWORK_THREAD);
#endif
}

// Cluster Basic Information del endpoint 0 (antes de begin()).
inline void identidad(const char *producto) {
  Matter.setVendorName("Libro ESP32");
  Matter.setProductName(producto);
  Matter.setSerialNumber("LIBRO-50-0001");
}

inline const char *nombreRed(matterNetwork_t red) {
  switch (red) {
    case MATTER_NETWORK_WIFI:   return "WiFi";
    case MATTER_NETWORK_THREAD: return "Thread";
    case MATTER_NETWORK_ETHERNET: return "Ethernet";
    default:                    return "ninguna aún";
  }
}

// Tras Matter.begin(): códigos para la app y estado.
inline void mostrarCodigos() {
  Serial.printf("Código manual: %s\n",
                Matter.getManualPairingCode().c_str());
  Serial.printf("QR: %s\n", Matter.getOnboardingQRCodeUrl().c_str());
  Serial.printf("Puesto en marcha: %s  red: %s\n",
                Matter.isDeviceCommissioned() ? "sí" : "no",
                nombreRed(Matter.getActiveNetwork()));
}
