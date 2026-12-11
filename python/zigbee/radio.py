"""Canales y tiempos de la capa física IEEE 802.15.4 en 2,4 GHz (capítulo 47).

Fuentes:
- IEEE Std 802.15.4-2006, §6.1.2.1 (página de canales 0): centro del canal
  k = 11…26 en Fc = 2405 + 5·(k − 11) MHz; tabla 1: O-QPSK a 250 kbit/s,
  62,5 ksímbolos/s y 2 Mchip/s; tablas 19 y 20: preámbulo de 4 octetos y
  SFD de 1 octeto; §6.3.3: PHR de 1 octeto; tabla 22: aMaxPHYPacketSize
  = 127 y aTurnaroundTime = 12 símbolos; tabla 3: LIFS = 40 y SIFS = 12
  símbolos; tabla 86: macMinBE = 3, macMaxBE = 5, macMaxCSMABackoffs = 4; tabla 85:
  aUnitBackoffPeriod = 20 símbolos y aMaxSIFSFrameSize = 18; CCA de 8 símbolos (§6.9.9);
  ecuación (13): macAckWaitDuration; figura E.1: canales WiFi de 22 MHz.
- Hojas de datos ESP32-H2 v1.3 (tabla 6-10) y ESP32-C6 v1.6 (tabla 6-16):
  2405 ~ 2480 MHz, 16 canales separados 5 MHz, del 11 al 26.
- WiFi: centro en 2407 + 5·n MHz (n = 1…13), como en el capítulo 39.
"""
from __future__ import annotations

SIMBOLO_US = 16.0             # 1 / 62,5 ksímbolos/s
OCTETO_US = 2 * SIMBOLO_US    # 4 bits por símbolo: 2 símbolos por octeto
SHR_OCTETOS = 4 + 1           # preámbulo + SFD
PHR_OCTETOS = 1
MAX_PSDU = 127                # aMaxPHYPacketSize
TURNAROUND_SIM = 12
UNIT_BACKOFF_SIM = 20
CCA_SIM = 8
LIFS_SIM, SIFS_SIM = 40, 12
MAX_SIFS_OCTETOS = 18         # aMaxSIFSFrameSize: tramas ≤ 18 octetos usan SIFS
MAC_MIN_BE = 3
ACK_PSDU = 5                  # FCF 2 + secuencia 1 + FCS 2
ANCHO_15_4_MHZ = 2.0          # figura E.1 de la norma
ANCHO_WIFI_DSSS_MHZ = 22.0    # figura E.1 de la norma (802.11b)
ANCHO_WIFI_HT20_MHZ = 56 * 0.3125   # 56 subportadoras de 312,5 kHz = 17,5 MHz


def centro_15_4(k: int) -> int:
    """Frecuencia central (MHz) del canal k de la página 0, banda de 2,4 GHz."""
    if not 11 <= k <= 26:
        raise ValueError("en 2,4 GHz los canales van del 11 al 26")
    return 2405 + 5 * (k - 11)


def centro_wifi(n: int) -> int:
    """Frecuencia central (MHz) del canal WiFi n de 2,4 GHz."""
    if n == 14:
        return 2484
    if not 1 <= n <= 13:
        raise ValueError("canal WiFi de 1 a 14")
    return 2407 + 5 * n


def solapan(k: int, n: int, ancho_wifi: float = ANCHO_WIFI_DSSS_MHZ) -> bool:
    """¿Se pisan el canal 802.15.4 k y el WiFi n? Dos bandas de anchos a y b
    centradas en f1 y f2 se solapan si |f1 − f2| < (a + b) / 2."""
    return abs(centro_15_4(k) - centro_wifi(n)) < (ancho_wifi + ANCHO_15_4_MHZ) / 2


def libres(wifi: list[int], ancho_wifi: float = ANCHO_WIFI_DSSS_MHZ) -> list[int]:
    """Canales 802.15.4 que no pisan ninguno de los canales WiFi dados."""
    return [k for k in range(11, 27) if not any(solapan(k, n, ancho_wifi) for n in wifi)]


def pisados_por(n: int, ancho_wifi: float = ANCHO_WIFI_DSSS_MHZ) -> list[int]:
    """Canales 802.15.4 que pisa el canal WiFi n."""
    return [k for k in range(11, 27) if solapan(k, n, ancho_wifi)]


def tiempo_en_aire_us(psdu: int) -> float:
    """Duración de una trama con psdu octetos de MAC (cabeceras + datos + FCS)."""
    if not 0 <= psdu <= MAX_PSDU:
        raise ValueError(f"el PSDU va de 0 a {MAX_PSDU} octetos")
    return (SHR_OCTETOS + PHR_OCTETOS + psdu) * OCTETO_US


def espera_ack_us() -> float:
    """macAckWaitDuration = aUnitBackoffPeriod + aTurnaroundTime + phySHRDuration
    + 6·phySymbolsPerOctet (ecuación 13), en microsegundos."""
    shr_sim = SHR_OCTETOS * 2
    return (UNIT_BACKOFF_SIM + TURNAROUND_SIM + shr_sim + 6 * 2) * SIMBOLO_US


def backoff_medio_us(be: int = MAC_MIN_BE) -> float:
    """Espera aleatoria media del primer intento de CSMA-CA: (2^BE − 1)/2 periodos."""
    return (2 ** be - 1) / 2 * UNIT_BACKOFF_SIM * SIMBOLO_US


def ciclo_unicast_us(psdu: int) -> float:
    """Ocupación del canal de una trama con ACK, primer intento, canal libre:
    backoff medio + CCA + giro RX→TX + trama + giro + ACK + espacio entre tramas."""
    ifs = SIFS_SIM if psdu <= MAX_SIFS_OCTETOS else LIFS_SIM
    return (backoff_medio_us() + CCA_SIM * SIMBOLO_US + TURNAROUND_SIM * SIMBOLO_US
            + tiempo_en_aire_us(psdu) + TURNAROUND_SIM * SIMBOLO_US
            + tiempo_en_aire_us(ACK_PSDU) + ifs * SIMBOLO_US)
