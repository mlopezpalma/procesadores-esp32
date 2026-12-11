"""Lee los mensajes de subida del servidor MQTT de The Things Stack.

Tema: v3/{aplicación}@ttn/devices/{dispositivo}/up (documentación de
The Things Stack, «MQTT Server»). El JSON trae la carga en base64
(frm_payload), la decodificada si la aplicación tiene decodificador
(decoded_payload) y lo que midió cada pasarela (rx_metadata).

Uso:  python -m lora.ttn --usuario miapp@ttn --clave NNSXS.… \\
          [--host eu1.cloud.thethings.network] [--influx medidas.lp]
"""
from __future__ import annotations

import argparse
import base64
import json
import ssl
from dataclasses import dataclass, field

from . import carga


@dataclass
class Subida:
    dispositivo: str
    f_port: int
    bytes: bytes
    datos: dict
    sf: int | None
    bw_hz: int | None
    frecuencia_hz: int | None
    pasarelas: list = field(default_factory=list)

    @property
    def mejor_rssi(self):
        return max((p["rssi"] for p in self.pasarelas), default=None)

    @property
    def mejor_snr(self):
        return max((p["snr"] for p in self.pasarelas), default=None)


def leer_subida(texto) -> Subida:
    """Convierte el JSON de un mensaje …/up en una Subida."""
    m = json.loads(texto)
    up = m["uplink_message"]
    crudo = base64.b64decode(up.get("frm_payload", ""))
    datos = up.get("decoded_payload")
    if datos is None and len(crudo) == carga.LARGO:
        datos = carga.decodificar(crudo)   # TTN sin decodificador
    ajustes = up.get("settings", {})
    lora = ajustes.get("data_rate", {}).get("lora", {})
    frec = ajustes.get("frequency")
    pas = [{"pasarela": r.get("gateway_ids", {}).get("gateway_id"),
            "rssi": r.get("rssi"), "snr": r.get("snr")}
           for r in up.get("rx_metadata", [])]
    return Subida(m["end_device_ids"]["device_id"], up.get("f_port", 0),
                  crudo, datos or {}, lora.get("spreading_factor"),
                  lora.get("bandwidth"), int(frec) if frec else None,
                  pas)


def a_linea_influx(s: Subida, ns: int) -> str:
    """Protocolo de líneas de InfluxDB: medida,etiquetas campos t."""
    campos = {k: v for k, v in s.datos.items()
              if isinstance(v, (int, float))}
    if s.mejor_rssi is not None:
        campos["rssi"] = s.mejor_rssi
    if s.mejor_snr is not None:
        campos["snr"] = s.mejor_snr
    texto = ",".join(f"{k}={float(v)}"
                     for k, v in sorted(campos.items()))
    return f"lorawan,dispositivo={s.dispositivo},sf={s.sf} {texto} {ns}"


def principal() -> None:   # pragma: no cover - necesita la red de TTN
    import time

    import paho.mqtt.client as mqtt

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--host", default="eu1.cloud.thethings.network")
    ap.add_argument("--puerto", type=int, default=8883)
    ap.add_argument("--usuario", required=True, help="aplicación@ttn")
    ap.add_argument("--clave", required=True, help="clave de API")
    ap.add_argument("--influx", help="archivo de líneas para InfluxDB")
    a = ap.parse_args()

    def al_conectar(cli, _u, _f, rc, _p):
        print("conectado:", rc)
        cli.subscribe(f"v3/{a.usuario}/devices/+/up")   # solo QoS 0

    def al_recibir(_cli, _u, msg):
        s = leer_subida(msg.payload)
        print(s.dispositivo, s.datos, "RSSI", s.mejor_rssi,
              "SNR", s.mejor_snr, f"SF{s.sf}")
        if a.influx:
            with open(a.influx, "a", encoding="utf-8") as f:
                f.write(a_linea_influx(s, time.time_ns()) + "\n")

    cli = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    cli.username_pw_set(a.usuario, a.clave)
    if a.puerto == 8883:
        cli.tls_set(cert_reqs=ssl.CERT_REQUIRED)
    cli.on_connect, cli.on_message = al_conectar, al_recibir
    cli.connect(a.host, a.puerto)
    cli.loop_forever()


if __name__ == "__main__":
    principal()
