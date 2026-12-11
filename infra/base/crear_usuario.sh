#!/bin/sh
# Crea o cambia un usuario de Mosquitto dentro del contenedor.
#   ./crear_usuario.sh <usuario>     (pide la clave dos veces)
# La clave se guarda con hash en mosquitto/config/passwd, nunca en
# claro. Permisos 0700 y dueño mosquitto: el broker del contenedor
# corre con ese usuario. Mosquitto 2.1.4 avisa de que el dueño «no
# es root», pero si se lo damos a root no puede abrirlo (probado).
# A la ACL le pide lo mismo.
# Después: docker compose restart mosquitto.
set -eu
[ $# -eq 1 ] || { echo "uso: $0 <usuario>"; exit 1; }
C=/mosquitto/config
docker compose run --rm --no-deps mosquitto sh -c \
  "touch $C/passwd && mosquitto_passwd $C/passwd '$1' && \
   chown mosquitto:mosquitto $C/passwd $C/acl && \
   chmod 0700 $C/passwd $C/acl"
