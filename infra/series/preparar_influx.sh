#!/bin/sh
# Primera puesta en marcha de InfluxDB (capítulo 61): crea el
# usuario, la organización «casa», el bucket «libro» (30 días), el
# bucket «libro-1h» con su tarea de medias horarias, y tres tokens
# con permisos mínimos. Lee las claves del .env.
# No usamos las variables DOCKER_INFLUXDB_INIT_* de la imagen: con
# la 2.10.1, en una máquina lenta, su asistente pregunta antes de
# que InfluxDB termine de arrancar, recibe un 503 y lo reintenta
# sin fin (lo vimos al probar este archivo).
set -eu
cd "$(dirname "$0")"
. ./.env
docker compose up -d influxdb
# «influx ping» contesta antes de que acaben las migraciones; la
# ruta /api/v2/setup da 503 hasta que InfluxDB está listo de verdad.
until docker compose exec -T influxdb \
      curl -sf http://localhost:8086/api/v2/setup >/dev/null 2>&1
do sleep 2; done
docker compose exec -T influxdb influx setup -f \
  -u "$INFLUX_USUARIO" -p "$INFLUX_CLAVE" -t "$INFLUX_TOKEN_ADMIN" \
  -o casa -b libro -r 30d
# Bucket sin caducidad para las medias horarias y la tarea que lo
# llena (tareas/reducir.flux).
docker compose exec -T influxdb influx bucket create -n libro-1h -r 0
docker compose cp tareas/reducir.flux influxdb:/tmp/reducir.flux
docker compose exec -T influxdb influx task create -f /tmp/reducir.flux
B=$(docker compose exec -T influxdb \
      influx bucket list -n libro --hide-headers | cut -f1)
token() {     # descripción y permiso: --write-bucket o --read-bucket
  docker compose exec -T influxdb influx auth create -d "$1" \
    "$2" "$B" --json | sed -n 's/.*"token": "\(.*\)".*/\1/p'
}
echo "INFLUX_TOKEN_TELEGRAF=$(token telegraf --write-bucket)"
echo "INFLUX_TOKEN_GRAFANA=$(token grafana --read-bucket)"
echo "# para include/secretos.h del 61a (uno por placa si quieres):"
echo "INFLUX_TOKEN placa=$(token esp32 --write-bucket)"
