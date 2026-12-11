#!/bin/sh
# Capítulo 63 — Instala en el volumen /data los nodos de
# node-red/package.json (versiones fijas) y reinicia Node-RED.
set -e
cd "$(dirname "$0")"
docker compose exec -w /data nodered npm install --omit=dev \
    --no-audit --no-fund
docker compose restart nodered
