"""Bluetooth LE desde el PC (capítulos 45 y 46).

Módulos:
  ad          estructuras AD de los anuncios (decodificar y construir)
  gatt        UUID del SIG y formatos de Heart Rate, Temperature...
  balizas     iBeacon y Eddystone (UID, URL, TLM)
  termometros Xiaomi LYWSD03MMC con firmware pvvx/ATC
  enlace      canales, tiempos en el aire, caudal y consumo
  rssi        distancia por RSSI con el modelo log-distancia
  cliente     escaneo y conexión con bleak (Linux, Windows, macOS)
"""
from .ad import construir, decodificar, estructuras, uuid16_a_128

__all__ = ["construir", "decodificar", "estructuras", "uuid16_a_128"]
