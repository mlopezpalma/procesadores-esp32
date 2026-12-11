#!/usr/bin/env bash
# Crea el archivo de contraseñas de Mosquitto con un usuario por placa.
# Uso: ./crear_usuarios.sh panel sensor1 rele1 …   (pide cada clave)
# En Windows y macOS, mosquitto_passwd va con el propio Mosquitto.
set -euo pipefail
[ -f passwd ] || { touch passwd; chmod 600 passwd; }
for U in "$@"; do
  mosquitto_passwd passwd "$U"       # pide la clave dos veces
done
echo "Recarga Mosquitto para que lea el archivo (kill -HUP o reinicio)."
