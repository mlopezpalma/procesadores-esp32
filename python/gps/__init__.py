"""GPS desde el PC (capítulo 23): NMEA, UBX, geodesia, GPX y mapas.

Módulos:
  nmea    suma de control y lectura de frases con pynmea2
  geo     distancia (haversine), rumbo y geovalla
  ubx     tramas UBX de u-blox con su suma Fletcher-8
  gpx     lectura y escritura de rutas GPX 1.1
  lector  lee un GPS por el puerto serie (pyserial) y guarda la ruta
  mapa    dibuja la ruta en un mapa HTML (folium)
"""
from .geo import distancia_haversine, geovalla, rumbo_inicial
from .nmea import Fijo, checksum, frase_valida, leer_frase, poner_checksum
from .ubx import trama_ubx, cfg_rate

__all__ = ["checksum", "frase_valida", "poner_checksum", "leer_frase",
           "Fijo", "distancia_haversine", "rumbo_inicial", "geovalla",
           "trama_ubx", "cfg_rate"]
