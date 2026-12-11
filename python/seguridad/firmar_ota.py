"""Firma de imágenes OTA para el ESP32 con OpenSSL, en el formato del núcleo Arduino-ESP32 3.3.13.

Formato (Updater.cpp y tools/bin_signing.py del núcleo, con UPDATE_SIGN): binario || firma, con la firma rellenada
con ceros hasta 512 B. Para ECDSA, la firma es DER (SEQUENCE {r, s}) sobre SHA-256 del binario sin la firma.
Aquí se usa la orden `openssl` en lugar de la biblioteca `cryptography`, para no instalar nada.

    python -m seguridad.firmar_ota clave privada.pem                    # P-256 nueva (guárdala fuera del repo)
    python -m seguridad.firmar_ota firmar firmware.bin privada.pem firmado.bin
    python -m seguridad.firmar_ota verificar firmado.bin publica.pem
    python -m seguridad.firmar_ota cabeceras publica.pem privada.pem carpeta_include/
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RELLENO = 512                      # tamaño fijo de la firma en el núcleo 3.3.13 (Updater.cpp)
OPENSSL = shutil.which("openssl") or "openssl"


def _ssl(*args: str, entrada: bytes | None = None) -> bytes:
    r = subprocess.run([OPENSSL, *args], input=entrada, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode(errors="replace").strip() or "openssl falló")
    return r.stdout


def nueva_clave(privada: Path) -> None:
    """Clave ECDSA P-256 (prime256v1). Quien la tenga puede firmar firmware que tus placas aceptarán."""
    _ssl("ecparam", "-name", "prime256v1", "-genkey", "-noout", "-out", str(privada))
    privada.chmod(0o600)


def publica_pem(privada: Path) -> bytes:
    return _ssl("ec", "-in", str(privada), "-pubout")


def firmar_bytes(datos: bytes, privada: Path) -> bytes:
    """Firma DER de SHA-256(datos) y la devuelve rellenada con ceros hasta 512 B."""
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "datos.bin"
        f.write_bytes(datos)
        firma = _ssl("dgst", "-sha256", "-sign", str(privada), str(f))
    if not 8 <= len(firma) <= RELLENO:
        raise ValueError(f"firma de {len(firma)} B")
    return firma + b"\0" * (RELLENO - len(firma))


def separar(firmado: bytes) -> tuple[bytes, bytes]:
    """(binario, firma DER sin relleno). La longitud DER sale de su cabecera, como en Updater_Signing.cpp."""
    if len(firmado) < RELLENO:
        raise ValueError("demasiado corto para llevar firma")
    binario, bloque = firmado[:-RELLENO], firmado[-RELLENO:]
    if bloque[0] != 0x30:
        raise ValueError("la firma no empieza por una SEQUENCE DER")
    if bloque[1] < 0x80:
        n = 2 + bloque[1]
    elif bloque[1] == 0x81:
        n = 3 + bloque[2]
    else:
        raise ValueError("longitud DER no admitida")
    return binario, bloque[:n]


def verificar_bytes(firmado: bytes, publica: Path) -> bool:
    binario, firma = separar(firmado)
    with tempfile.TemporaryDirectory() as d:
        (Path(d) / "b").write_bytes(binario)
        (Path(d) / "f").write_bytes(firma)
        r = subprocess.run([OPENSSL, "dgst", "-sha256", "-verify", str(publica), "-signature",
                            str(Path(d) / "f"), str(Path(d) / "b")], capture_output=True)
    return r.returncode == 0


def _c_bytes(b: bytes, por_linea: int = 12) -> str:
    filas = [", ".join(f"0x{x:02x}" for x in b[i:i + por_linea]) for i in range(0, len(b), por_linea)]
    return "\n".join("    " + f + "," for f in filas)


def cabeceras(publica: Path, privada: Path, carpeta: Path, mensaje: bytes = b"Prueba de firma del libro ESP32") -> None:
    """Escribe clave_publica.h y prueba_firmada.h (un mensaje firmado para la autoprueba de la placa)."""
    pem = publica.read_text().strip().splitlines()
    lineas = "\n".join(f'    "{l}\\n"' for l in pem)
    (carpeta / "clave_publica.h").write_text(
        "// Clave pública ECDSA P-256 para verificar las OTA (capítulo 80).\n"
        "// La generó seguridad/firmar_ota.py; la privada NO está en el\n"
        "// repositorio. Sustitúyela por la tuya antes de usar la OTA.\n"
        "#pragma once\n"
        f"static const char CLAVE_PUBLICA_PEM[] =\n{lineas};\n", encoding="utf-8")
    firmado = mensaje + firmar_bytes(mensaje, privada)
    (carpeta / "prueba_firmada.h").write_text(
        "// Mensaje firmado con la clave de clave_publica.h, en el mismo\n"
        "// formato que una OTA (datos || firma DER rellenada a 512 B).\n"
        "// Lo usa la autoprueba del verificador al arrancar.\n"
        "#pragma once\n#include <stdint.h>\n"
        f"static const uint8_t PRUEBA_FIRMADA[{len(firmado)}] = {{\n{_c_bytes(firmado)}\n}};\n",
        encoding="utf-8")


def main(argv: list[str]) -> int:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    s = a.add_subparsers(dest="orden", required=True)
    s.add_parser("clave").add_argument("privada", type=Path)
    f = s.add_parser("firmar")
    f.add_argument("binario", type=Path), f.add_argument("privada", type=Path), f.add_argument("salida", type=Path)
    v = s.add_parser("verificar")
    v.add_argument("firmado", type=Path), v.add_argument("publica", type=Path)
    c = s.add_parser("cabeceras")
    c.add_argument("publica", type=Path), c.add_argument("privada", type=Path), c.add_argument("carpeta", type=Path)
    args = a.parse_args(argv)
    if args.orden == "clave":
        nueva_clave(args.privada)
        sys.stdout.write(publica_pem(args.privada).decode())
    elif args.orden == "firmar":
        datos = args.binario.read_bytes()
        args.salida.write_bytes(datos + firmar_bytes(datos, args.privada))
        print(f"{args.salida}: {len(datos)} B de firmware + {RELLENO} B de firma")
    elif args.orden == "verificar":
        ok = verificar_bytes(args.firmado.read_bytes(), args.publica)
        print("firma válida" if ok else "FIRMA NO VÁLIDA")
        return 0 if ok else 1
    else:
        cabeceras(args.publica, args.privada, args.carpeta)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
