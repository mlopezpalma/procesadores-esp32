"""Paquete dsp del libro (capítulos 64 y 65): diseño de filtros FIR e IIR,
cuantificación en Q15, cabeceras C++ para el ESP32, ponderación A,
algoritmos de análisis (Goertzel, autocorrelación, DTMF, voz) y efectos
de audio de referencia con los que se comprueba el C++ del ESP32.

Requiere NumPy y SciPy. Uso típico:
    from dsp import diseno, cabeceras
    h = diseno.fir_ventana(63, 3000, 16000)
"""
