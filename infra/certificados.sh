#!/usr/bin/env bash
# Genera una autoridad de certificación (CA) propia, el certificado del
# broker y un certificado de cliente por placa, con OpenSSL 1.1.1 o 3.
# También escribe un .h por placa con los PEM listos para el ESP32.
#
# Uso: ./certificados.sh CARPETA HOST_DEL_BROKER [placa1 placa2 ...]
#   ./certificados.sh certs 192.168.1.10 sensor1 rele1
#
# Claves de curva elíptica P-256 (prime256v1): el ESP32 las acelera por
# hardware y el apretón de manos es más corto que con RSA de 2048 bits.
set -euo pipefail
DIR=${1:?falta la carpeta}; HOST=${2:?falta el host del broker}
shift 2
DIAS_CA=3650; DIAS=825
mkdir -p "$DIR"; cd "$DIR"

clave() { openssl ecparam -name prime256v1 -genkey -noout -out "$1"; }

# 1. CA: la firma de todos. Su clave privada no sale de este equipo.
if [ ! -f ca.key ]; then
  clave ca.key
  openssl req -x509 -new -key ca.key -sha256 -days $DIAS_CA \
    -subj "/CN=CA del libro ESP32" -out ca.crt
fi

# 2. Broker: el nombre o la IP que usan los clientes van en el SAN.
SAN="DNS:$HOST"
[[ $HOST =~ ^[0-9.]+$ ]] && SAN="IP:$HOST"
SAN="$SAN,DNS:localhost,IP:127.0.0.1"
clave servidor.key
openssl req -new -key servidor.key -subj "/CN=$HOST" -out servidor.csr
printf "subjectAltName=%s\nextendedKeyUsage=serverAuth\n" "$SAN" \
  > srv.ext
openssl x509 -req -in servidor.csr -CA ca.crt -CAkey ca.key \
  -CAcreateserial -days $DIAS -sha256 -extfile srv.ext -out servidor.crt

# 3. Un certificado de cliente por placa: su CN será su usuario MQTT
#    (use_identity_as_username en Mosquitto).
for PLACA in "$@"; do
  clave "$PLACA.key"
  openssl req -new -key "$PLACA.key" -subj "/CN=$PLACA" \
    -out "$PLACA.csr"
  echo "extendedKeyUsage=clientAuth" > cli.ext
  openssl x509 -req -in "$PLACA.csr" -CA ca.crt -CAkey ca.key \
    -CAcreateserial -days $DIAS -sha256 -extfile cli.ext \
    -out "$PLACA.crt"
  {
    echo "// Certificados TLS de $PLACA, generados por certificados.sh."
    echo "// No lo subas al repositorio: contiene la clave privada."
    echo "#pragma once"
    echo "static const char CA_PEM[] = R\"PEM($(cat ca.crt)"
    echo ")PEM\";"
    echo "static const char CERT_PEM[] = R\"PEM($(cat "$PLACA.crt")"
    echo ")PEM\";"
    echo "static const char CLAVE_PEM[] = R\"PEM($(cat "$PLACA.key")"
    echo ")PEM\";"
  } > "tls_$PLACA.h"
done
rm -f ./*.csr ./*.ext
chmod 600 ./*.key
openssl verify -CAfile ca.crt servidor.crt "${@/%/.crt}"
