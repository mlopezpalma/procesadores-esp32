#!/bin/sh
# Copia de seguridad de los servicios del libro (capítulos 60-61).
#   ./copia.sh [carpeta]       por defecto ./guardadas
# Guarda, con la fecha en el nombre:
#   mosquitto-AAAAMMDD-hhmm.tgz   configuración, retenidos y sesiones
#   grafana-AAAAMMDD-hhmm.tgz     paneles, usuarios y alertas
#   influx-AAAAMMDD-hhmm/         influx backup (si está en marcha)
# y borra las viejas según rotacion.py (7 diarias, 4 semanales y
# 6 mensuales). Cópialo a cron o a un temporizador de systemd.
set -eu
AQUI=$(cd "$(dirname "$0")" && pwd)
DEST=${1:-$AQUI/guardadas}
mkdir -p "$DEST" && DEST=$(cd "$DEST" && pwd)
F=$(date +%Y%m%d-%H%M)
# La imagen de Mosquitto ya está descargada y trae tar: sirve de
# caja de herramientas para leer cualquier volumen.
CAJA=eclipse-mosquitto:2.1.4-alpine

volumen() {   # volumen o carpeta, y nombre de la copia
  docker run --rm -v "$1":/datos:ro -v "$DEST":/copia "$CAJA" \
    tar czf "/copia/$2-$F.tgz" -C /datos .
}

volumen libro_mosquitto-datos mosquitto
# passwd es del usuario mosquitto (0700): solo el contenedor lo lee.
volumen "$AQUI/../base/mosquitto/config" mosquitto-config

if docker volume inspect libro_grafana-datos >/dev/null 2>&1; then
  # Grafana guarda todo en SQLite: se para unos segundos para que
  # la copia no salga a medio escribir.
  docker compose -f "$AQUI/../series/compose.yaml" stop grafana
  volumen libro_grafana-datos grafana
  docker compose -f "$AQUI/../series/compose.yaml" start grafana
fi

if docker compose -f "$AQUI/../series/compose.yaml" ps -q influxdb \
    | grep -q .; then
  # influx backup hace una copia en caliente. Dentro del
  # contenedor, el CLI ya tiene el token de administrador: lo
  # guardó «influx setup» en /etc/influxdb2 (preparar_influx.sh).
  docker compose -f "$AQUI/../series/compose.yaml" exec -T influxdb \
    influx backup "/copias/influx-$F"
  # /copias es siempre ./guardadas: si el destino es otro, se mueve
  # allí (desde el contenedor, que puede con los permisos).
  [ "$DEST" = "$AQUI/guardadas" ] || docker run --rm -v "$DEST":/copia \
    -v "$AQUI/guardadas":/origen "$CAJA" mv "/origen/influx-$F" /copia/
fi

python3 "$AQUI/../../python/infra/rotacion.py" "$DEST" --borrar
echo "copias en $DEST"
