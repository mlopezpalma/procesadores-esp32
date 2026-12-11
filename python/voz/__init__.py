"""Paquete voz del libro (capítulo «Voz: reducción de ruido y
reconocimiento»). Son las referencias en Python de lo que hace
dsp_voz.h en el ESP32, y la pasarela de reconocimiento en el PC.

- senales: voz sintética, ruido blanco, rosa y de 50 Hz, mezcla a una
  SNR dada y medida de la SNR, todo con semilla fija.
- reduccion: análisis por tramas (STFT), estimación del ruido,
  puerta espectral, sustracción espectral y filtro de Wiener.
- adaptativos: LMS y NLMS, cancelación de ruido con referencia y de
  eco, con el detector de doble habla de Geigel.
- haz: formación de haz de retardo y suma con dos micrófonos.
- vad: detector de voz con suelo de ruido adaptativo.
- mfcc: coeficientes cepstrales en escala mel.
- ordenes: de un texto en español a una orden de la lámpara.
- pasarela: servidor HTTP que recibe un WAV del ESP32, lo transcribe
  en local (Whisper) y devuelve la orden.

Requiere NumPy y SciPy. Las pruebas están en tests/test_voz.py.
"""
