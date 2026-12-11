"""Pruebas del capítulo 80 (seguridad). Ninguna toca una placa ni un eFuse real.

1. Provisión: provision.h del proyecto 80a, compilado con g++, entiende las líneas que escribe seguridad/provision.py
   y rechaza claves largas, caracteres raros, hexadecimal impar y valores de más de 256 B.
2. Firma de OTA: seguridad/firmar_ota.py firma con OpenSSL en el formato del núcleo 3.3.13 (firma DER rellenada a
   512 B); una firma buena se acepta y un bit cambiado o otra clave se rechazan. Si está la herramienta del núcleo
   (tools/bin_signing.py, con el Python de PlatformIO), verifica nuestras firmas igual.
3. Las cabeceras de 80b: la prueba firmada verifica con la clave pública del repositorio.
4. eFuse virtuales (espefuse --virt): un eFuse quemado no vuelve a 0.
5. Auditoría: los patrones S1–S4 se detectan en proyectos de juguete, los comentarios no cuentan y 80a y 80b pasan.
6. Mosquitto endurecido (infra/seguridad): sin certificado no se entra, la ACL limita cada placa a su rama y el 1883
   solo escucha en 127.0.0.1 con usuario y clave.
"""
from __future__ import annotations

import re
import shutil
import ssl
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent))

from mqtt import broker_local  # noqa: E402
from seguridad import auditar as A  # noqa: E402
from seguridad import efuse_virtual, firmar_ota as F  # noqa: E402
from seguridad.provision import linea_pon  # noqa: E402

REPO = AQUI.parents[1]
P79A = REPO / "proyectos" / "80a-nvs-cifrado"
P79B = REPO / "proyectos" / "80b-ota-firmada"
INFRA = REPO / "infra"
NUCLEO = Path.home() / ".platformio" / "packages" / "framework-arduinoespressif32"
PY_PIO = Path.home() / ".platformio" / "penv" / "bin" / "python"
con_openssl = pytest.mark.skipif(not shutil.which("openssl"), reason="sin openssl")


# ---------- 1. Provisión ----------
@pytest.fixture(scope="module")
def arnes(tmp_path_factory):
    gxx = shutil.which("g++")
    if not gxx:
        pytest.skip("sin g++")
    exe = tmp_path_factory.mktemp("prov") / "arnes"
    subprocess.run([gxx, "-std=c++17", "-Wall", "-Wextra", "-Werror", "-I", str(P79A / "src"),
                    str(AQUI / "arnes_provision.cpp"), "-o", str(exe)], check=True)
    return lambda lineas: subprocess.run([str(exe)], input="\n".join(lineas) + "\n", capture_output=True,
                                         text=True, check=True).stdout.splitlines()


def test_provision_ida_y_vuelta(arnes):
    secreto = 'mi "clave" con espacios\ny salto'.encode()
    l = linea_pon("wifi_clave", secreto)
    assert l == "PON wifi_clave " + secreto.hex() + "\n"
    assert arnes([l.strip()]) == [f"PON|wifi_clave|{secreto.hex()}|"]
    assert arnes(["PON k ABCDEF"]) == ["PON|k|abcdef|"]          # mayúsculas valen
    assert arnes(["LEE mqtt_clave", "BORRA x", "DEMO", "ESTADO", ""]) == [
        "LEE|mqtt_clave||", "BORRA|x||", "DEMO|||", "ESTADO|||", "NADA|||"]


@pytest.mark.parametrize("linea,error", [
    ("PON " + "a" * 16 + " 00", "clave de más de 15 caracteres"),
    ("PON Clave 00", "clave: solo a-z, 0-9 y _"),
    ("PON clave 0", "valor: hexadecimal par"),
    ("PON clave 0g", "valor: hexadecimal par"),
    ("PON clave", "falta el valor"),
    ("PON clave " + "00" * 257, "valor de más de 256 B"),
    ("LEE", "falta la clave"),
    ("BORRAR x", "orden desconocida"),
    ("SECRETOS", "orden desconocida"),
])
def test_provision_rechaza(arnes, linea, error):
    tipo, *_, err = arnes([linea])[0].split("|")
    assert (tipo, err) == ("ERROR", error)


def test_provision_en_python_valida_igual():
    assert linea_pon("a" * 15, b"x" * 256).startswith("PON " + "a" * 15)
    for clave, valor in (("a" * 16, b"x"), ("Mayus", b"x"), ("ok", b""), ("ok", b"x" * 257)):
        with pytest.raises(ValueError):
            linea_pon(clave, valor)


# ---------- 2. Firma de OTA ----------
@pytest.fixture(scope="module")
def claves(tmp_path_factory):
    if not shutil.which("openssl"):
        pytest.skip("sin openssl")
    d = tmp_path_factory.mktemp("claves")
    for n in ("buena", "otra"):
        F.nueva_clave(d / f"{n}.pem")
        (d / f"{n}.pub").write_bytes(F.publica_pem(d / f"{n}.pem"))
    return d


def test_firma_formato_y_verificacion(claves):
    firmware = bytes(range(256)) * 40
    firmado = firmware + F.firmar_bytes(firmware, claves / "buena.pem")
    assert len(firmado) == len(firmware) + 512
    binario, der = F.separar(firmado)
    assert binario == firmware and der[0] == 0x30 and 8 <= len(der) <= 72
    assert firmado[len(firmware) + len(der):] == b"\0" * (512 - len(der))
    assert F.verificar_bytes(firmado, claves / "buena.pub")
    roto = bytearray(firmado)
    roto[100] ^= 0x01                                   # un bit del firmware
    assert not F.verificar_bytes(bytes(roto), claves / "buena.pub")
    assert not F.verificar_bytes(firmado, claves / "otra.pub")


@pytest.mark.skipif(not (PY_PIO.is_file() and (NUCLEO / "tools" / "bin_signing.py").is_file()),
                    reason="sin la herramienta de firma del núcleo")
def test_la_herramienta_del_nucleo_acepta_nuestra_firma(claves, tmp_path):
    firmware = b"firmware de prueba " * 100
    f = tmp_path / "firmado.bin"
    f.write_bytes(firmware + F.firmar_bytes(firmware, claves / "buena.pem"))
    r = subprocess.run([str(PY_PIO), str(NUCLEO / "tools" / "bin_signing.py"), "--verify", str(f),
                        "--pubkey", str(claves / "buena.pub")], capture_output=True, text=True)
    if "No module named" in r.stderr:
        pytest.skip("el Python de PlatformIO no tiene cryptography")
    assert r.returncode == 0 and "SUCCESSFUL" in r.stdout


# ---------- 3. Las cabeceras de 80b ----------
@con_openssl
def test_prueba_firmada_del_repositorio(tmp_path):
    pub = tmp_path / "pub.pem"
    pub.write_text("\n".join(re.findall(r'"([^"]*)\\n"', (P79B / "include" / "clave_publica.h").read_text())) + "\n")
    h = (P79B / "include" / "prueba_firmada.h").read_text()
    datos = bytes(int(x, 16) for x in re.findall(r"0x([0-9a-f]{2})", h))
    assert len(datos) == int(re.search(r"PRUEBA_FIRMADA\[(\d+)\]", h).group(1))
    assert F.verificar_bytes(datos, pub)
    assert not F.verificar_bytes(datos[:3] + bytes([datos[3] ^ 1]) + datos[4:], pub)


# ---------- 4. eFuse virtuales ----------
@pytest.mark.skipif(not efuse_virtual.disponible(), reason="sin tool-esptoolpy")
def test_un_efuse_quemado_no_vuelve():
    r = efuse_virtual.demostrar("esp32s3", "DIS_PAD_JTAG")
    assert r["antes"].startswith("False") and r["despues"].startswith("True")
    assert r["aviso"] and r["vuelta_rechazada"] and r["final"].startswith("True")


# ---------- 5. Auditoría ----------
def _proyecto(raiz: Path, nombre: str, codigo: str, ini: str = "", ejemplo: str | None = None) -> Path:
    p = raiz / nombre
    (p / "src").mkdir(parents=True)
    (p / "platformio.ini").write_text(ini)
    (p / "src" / "main.cpp").write_text(codigo)
    if ejemplo is not None:
        (p / "include").mkdir()
        (p / "include" / "secretos.ejemplo.h").write_text(ejemplo)
    return p


def test_auditoria_detecta_cada_fallo(tmp_path):
    bien = '#if __has_include("secretos.h")\n#include "secretos.h"\n#else\n#include "secretos.ejemplo.h"\n#endif\n'
    casos = {
        "s1": ('#include "secretos.h"\nvoid f(){WiFi.begin(A,B);}', None, "S1"),
        "s2": ('void f(){WiFi.begin("casa", "1234");}', None, "S2"),
        "s3": (bien + 'void f(){WiFi.begin(A,B); NetworkClientSecure t; t.setInsecure();}', "", "S3"),
        "s4": (bien + 'void f(){WiFi.begin(A,B); ArduinoOTA.begin();}', "", "S4"),
        "ok_comentario": (bien + '// nada de setInsecure()\nvoid f(){WiFi.begin(A,B); t.setCACert(X);}', "", None),
        "ok_ota_clave": (bien + 'void f(){WiFi.begin(A,B); ArduinoOTA.setPassword(C); ArduinoOTA.begin();}', "",
                         None),
    }
    for nombre, (codigo, ejemplo, esperado) in casos.items():
        r = A.auditar_proyecto(_proyecto(tmp_path, nombre, codigo, ejemplo=ejemplo))
        assert [f[:2] for f in r.fallos] == ([esperado] if esperado else []), nombre
    r = A.auditar_proyecto(_proyecto(tmp_path, "s5", bien + "void f(){WiFi.begin(A,B);}",
                                     ejemplo="#define MQTT_PUERTO 1883\n"))
    assert r.fallos == [] and r.avisos == ["S5 MQTT en 1883 sin TLS"]
    r = A.auditar_proyecto(_proyecto(tmp_path, "firmada", bien + "void f(){WiFi.begin(A,B); Update.begin(n);}",
                                     ini="build_flags = -DUPDATE_SIGN", ejemplo=""))
    assert r.ota and r.fallos == []


def test_auditoria_de_los_proyectos_del_capitulo():
    for p in (P79A, P79B, REPO / "proyectos" / "79b-nodo-reles"):
        assert A.auditar_proyecto(p).fallos == [], p.name
    assert A.auditar_proyecto(P79B).usa_tls and A.auditar_proyecto(P79B).ota
    res = A.auditar()
    assert A.resumen(res)["proyectos"] == len(res) > 100


# ---------- 6. Mosquitto endurecido ----------
@pytest.fixture(scope="module")
def broker_seguro(tmp_path_factory):
    if not (broker_local.disponible() and shutil.which("openssl")):
        pytest.skip("sin Mosquitto u openssl")
    d = tmp_path_factory.mktemp("seguro")
    certs = d / "certs"
    subprocess.run(["bash", str(INFRA / "certificados.sh"), str(certs), "127.0.0.1", "sensor1", "panel"],
                   check=True, capture_output=True)
    p_tls, p_local = broker_local.puerto_libre(), broker_local.puerto_libre()
    conf = (INFRA / "seguridad" / "mosquitto-seguro.conf").read_text()
    conf = (conf.replace("listener 8883", f"listener {p_tls} 127.0.0.1")
                .replace("listener 1883 127.0.0.1", f"listener {p_local} 127.0.0.1")
                .replace("../certs/", f"{certs}/").replace("./passwd", str(d / "passwd"))
                .replace("./acl-seguro", str(d / "acl")).replace("./datos/", f"{d}/datos/"))
    (d / "datos").mkdir()
    (d / "mosquitto.conf").write_text(conf)
    shutil.copy(INFRA / "seguridad" / "acl-seguro", d / "acl")
    (d / "passwd").touch()
    subprocess.run([broker_local.PASSWD, "-b", str(d / "passwd"), "homeassistant", "clave-larga-de-prueba"],
                   check=True, capture_output=True)
    proc = subprocess.Popen([broker_local.MOSQUITTO, "-c", str(d / "mosquitto.conf")],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        broker_local.esperar_puerto(p_tls)
        broker_local.esperar_puerto(p_local)
        yield {"tls": p_tls, "local": p_local, "certs": certs}
    finally:
        proc.terminate()
        proc.wait(5)


def _cliente(b, cert: str | None = None, usuario: str | None = None, clave: str | None = None):
    import paho.mqtt.client as mqtt
    c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    ok, recibidos = threading.Event(), []
    c.on_connect = lambda cl, u, f, rc, p: rc.is_failure or ok.set()
    c.on_message = lambda cl, u, m: recibidos.append((m.topic, m.payload.decode()))
    if usuario:
        c.username_pw_set(usuario, clave)
    try:
        if cert is not None or usuario is None:
            kw = {"ca_certs": str(b["certs"] / "ca.crt")}
            if cert:
                kw.update(certfile=str(b["certs"] / f"{cert}.crt"), keyfile=str(b["certs"] / f"{cert}.key"))
            c.tls_set(cert_reqs=ssl.CERT_REQUIRED, **kw)
            c.connect("127.0.0.1", b["tls"])
        else:
            c.connect("127.0.0.1", b["local"])
        c.loop_start()
        conectado = ok.wait(2)
    except (ssl.SSLError, OSError):
        conectado = False
    return c, conectado, recibidos


def test_sin_certificado_no_se_entra(broker_seguro):
    c, ok, _ = _cliente(broker_seguro)
    assert not ok
    c, ok, _ = _cliente(broker_seguro, usuario="anonimo", clave="x")       # local, clave mala
    assert not ok


def test_acl_limita_cada_placa_a_su_rama(broker_seguro):
    ha, ok, recibidos = _cliente(broker_seguro, usuario="homeassistant", clave="clave-larga-de-prueba")
    assert ok
    ha.subscribe("#", qos=1)
    time.sleep(0.3)
    s1, ok, _ = _cliente(broker_seguro, cert="sensor1")
    assert ok
    s1.publish("casa/sensor1/temperatura", "21.5", qos=1).wait_for_publish(2)
    s1.publish("casa/panel/set", "ON", qos=1).wait_for_publish(2)          # no es su rama
    s1.publish("casa/nodo-reles/r1/set", "ON", qos=1).wait_for_publish(2)  # tampoco
    pan, ok, _ = _cliente(broker_seguro, cert="panel")
    assert ok
    pan.publish("zigbee2mqtt/salon/lampara/set", '{"state":"ON"}', qos=1).wait_for_publish(2)
    pan.publish("casa/sensor1/temperatura", "99", qos=1).wait_for_publish(2)  # el panel no mide
    time.sleep(0.5)
    assert recibidos == [("casa/sensor1/temperatura", "21.5"), ("zigbee2mqtt/salon/lampara/set", '{"state":"ON"}')]
    for c in (ha, s1, pan):
        c.loop_stop()
        c.disconnect()
