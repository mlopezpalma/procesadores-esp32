"""Modelos de la capa física y de enlace de BLE (capítulos 45 y 46).

Todo lo que el libro calcula sobre canales, tiempos en el aire,
caudal y consumo sale de aquí (repo/calculos/cap45.py y cap46.py).

Fuentes (Bluetooth Core Specification 6.0, salvo que se diga):
- Vol 6, Part A, §2: 40 canales LE con centros cada 2 MHz de 2402 a
  2480 MHz. Vol 6, Part B, §1.4.1, tabla 1.3: índice de canal.
- Vol 6, Part B, §2.1: paquete LE 1M/2M = preámbulo (1 B en 1M, 2 B
  en 2M) + Access Address (4 B) + PDU (2-258 B) + CRC (3 B).
- Vol 6, Part B, §2.2, tabla 2.1: paquete Coded = preámbulo 80 µs +
  AA 256 µs + CI 16 µs + TERM1 24 µs (siempre S=8) y luego PDU, CRC
  y TERM2 a S=2 (16 µs por byte, TERM2 6 µs) o S=8 (64 µs por byte,
  TERM2 24 µs). La misma tabla limita la PDU Coded a 2056 bits (257 B)
  y da paquetes de 462 a 17 040 µs.
- Vol 6, Part B, §4.1.1: T_IFS = 150 µs entre paquetes.
- Vol 2, Part A, §2: Bluetooth clásico, f = 2402 + k MHz, k = 0..78.
- WiFi de 2,4 GHz: centro del canal n = 2407 + 5·n MHz (IEEE 802.11,
  tabla de canales; en.wikipedia.org/wiki/List_of_WLAN_channels).
  OFDM con subportadoras cada 312,5 kHz: 52 ocupadas en 802.11g
  (de -26 a +26 sin la central) y 56 en 802.11n HT20 (de -28 a +28).
"""
from __future__ import annotations

import math

T_IFS_US = 150.0
SUBPORTADORA_MHZ = 0.3125


# ---------- Canales ----------

def frecuencia_le(indice: int) -> int:
    """Índice de canal LE (0-39) -> frecuencia central en MHz.

    Los de anuncio (37, 38 y 39) están en 2402, 2426 y 2480 MHz; los
    de datos 0-10 van de 2404 a 2424 y los 11-36, de 2428 a 2478.
    """
    if indice == 37:
        return 2402
    if indice == 38:
        return 2426
    if indice == 39:
        return 2480
    if 0 <= indice <= 10:
        return 2404 + 2 * indice
    if 11 <= indice <= 36:
        return 2428 + 2 * (indice - 11)
    raise ValueError("índice de canal LE: 0 a 39")


def frecuencia_wifi(canal: int) -> int:
    """Canal WiFi de 2,4 GHz (1-13) -> frecuencia central en MHz."""
    if not 1 <= canal <= 13:
        raise ValueError("canal WiFi europeo: 1 a 13")
    return 2407 + 5 * canal


def semiancho_wifi(norma: str = "n") -> float:
    """Medio ancho ocupado por el OFDM de 20 MHz, en MHz.

    Las subportadoras extremas están en ±26 (g) o ±28 (n) veces
    312,5 kHz; se suma media subportadora a cada lado.
    """
    k = {"g": 26, "n": 28}[norma]
    return (k + 0.5) * SUBPORTADORA_MHZ


def margen_anuncio(indice: int, canales=(1, 6, 11),
                   norma: str = "n") -> float:
    """MHz libres entre el canal LE (±1 MHz) y el WiFi más cercano.

    Negativo si se solapan. Hipótesis: espectro WiFi plano dentro del
    ancho ocupado y nulo fuera (se ignoran los lóbulos laterales que
    permite la máscara espectral).
    """
    f = frecuencia_le(indice)
    s = semiancho_wifi(norma)
    return min(abs(f - frecuencia_wifi(c)) - s - 1.0 for c in canales)


# ---------- Tiempos en el aire ----------

def tiempo_paquete_us(pdu_bytes: int, phy: str = "1M") -> float:
    """Duración de un paquete LE con una PDU de pdu_bytes bytes.

    phy: "1M", "2M", "S2" (Coded, 500 kbit/s) o "S8" (125 kbit/s).
    """
    if not 2 <= pdu_bytes <= 258:
        raise ValueError("la PDU ocupa de 2 a 258 B")
    if phy == "1M":
        return (1 + 4 + pdu_bytes + 3) * 8.0
    if phy == "2M":
        return (2 + 4 + pdu_bytes + 3) * 8.0 / 2
    if phy in ("S2", "S8"):
        if pdu_bytes > 257:   # tabla 2.1: PDU de 16 a 2056 bits
            raise ValueError("en Coded PHY la PDU ocupa de 2 a 257 B")
        us_byte, term2 = (16.0, 6.0) if phy == "S2" else (64.0, 24.0)
        return 80 + 256 + 16 + 24 + (pdu_bytes + 3) * us_byte + term2
    raise ValueError("phy: 1M, 2M, S2 o S8")


def evento_anuncio_us(datos_ad: int, canales: int = 3) -> float:
    """Tiempo en el aire de un evento de anuncio heredado (1M).

    PDU = cabecera (2 B) + AdvA (6 B) + datos AD (0-31 B). Solo cuenta
    la emisión; no el cambio de canal ni la escucha de peticiones.
    """
    if not 0 <= datos_ad <= 31:
        raise ValueError("anuncio heredado: 0 a 31 B de datos")
    return canales * tiempo_paquete_us(2 + 6 + datos_ad, "1M")


# ---------- Caudal ----------

def util_por_paquete(mtu: int, pdu_datos: int) -> int:
    """Bytes de aplicación de una notificación que cabe en una PDU.

    Notificación ATT = 1 B de código + 2 B de handle + valor
    (MTU - 3); L2CAP añade 4 B. La PDU de datos lleva 2 B de cabecera
    y hasta pdu_datos (27 sin DLE, 251 con DLE) de carga.
    """
    return min(mtu - 3, pdu_datos - 4)


def caudal_kbit_s(intervalo_ms: float, mtu: int = 247,
                  pdu_datos: int = 251, phy: str = "1M",
                  margen_us: float = 0.0) -> float:
    """Techo teórico de notificaciones de un periférico a un central.

    Hipótesis: el periférico siempre tiene datos (bit MD a 1), cada
    paquete suyo se confirma con un paquete vacío del central (PDU de
    2 B), separados por T_IFS, y caben tantos pares como entren en el
    intervalo menos margen_us. Sin pérdidas ni retransmisiones. Las
    pilas reales limitan además por memoria y por la duración del
    evento de conexión: el valor medido es siempre menor.
    """
    par = (tiempo_paquete_us(pdu_datos + 2, phy)
           + tiempo_paquete_us(2, phy) + 2 * T_IFS_US)
    n = math.floor((intervalo_ms * 1000 - margen_us) / par)
    return n * util_por_paquete(mtu, pdu_datos) * 8 / intervalo_ms


# ---------- Consumo ----------

def corriente_media_ua(carga_evento_uc: float, periodo_s: float,
                       reposo_ua: float) -> float:
    """Corriente media = reposo + carga de cada evento / periodo.

    carga en µC (= mA·ms), periodo en s y corrientes en µA.
    """
    return reposo_ua + carga_evento_uc / periodo_s


def autonomia_dias(capacidad_mah: float, corriente_ua: float) -> float:
    """Días que dura una pila ideal (sin autodescarga ni caída de
    tensión) con una corriente media constante."""
    return capacidad_mah * 1000 / corriente_ua / 24
