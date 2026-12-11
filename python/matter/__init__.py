"""Matter desde el PC (capítulo 50).

Módulos:
  onboarding  código QR (base38) y código manual (Verhoeff) de la
              puesta en marcha: generar, leer y comprobar
"""
from .onboarding import Carga, codigo_manual, leer_qr, qr

__all__ = ["Carga", "codigo_manual", "leer_qr", "qr"]
