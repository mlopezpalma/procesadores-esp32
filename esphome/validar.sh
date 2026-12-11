#!/bin/sh
# Capítulo 62 — Valida (y, con «compile», compila) todas las placas
# ESPHome del libro en una copia temporal, para no dejar .esphome/
# dentro del repositorio. Usa secrets.ejemplo.yaml si no hay
# secrets.yaml. Uso: ./validar.sh [config|compile]
set -e
ORDEN=${1:-config}
AQUI=$(cd "$(dirname "$0")" && pwd)
COPIA=$(mktemp -d)
trap 'rm -rf "$COPIA"' EXIT
cp -r "$AQUI"/. "$COPIA"/
[ -f "$COPIA/secrets.yaml" ] || cp "$COPIA/secrets.ejemplo.yaml" "$COPIA/secrets.yaml"
for placa in "$COPIA"/*.yaml; do
  case $(basename "$placa") in secrets*) continue ;; esac
  printf '%s: ' "$(basename "$placa")"
  if esphome "$ORDEN" "$placa" > "$placa.log" 2>&1; then
    echo bien
  else
    echo MAL; tail -25 "$placa.log"; exit 1
  fi
done
