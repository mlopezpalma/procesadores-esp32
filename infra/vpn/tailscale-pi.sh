#!/bin/sh
# Tailscale en la Raspberry Pi: acceso desde fuera sin abrir ningún
# puerto del router (Infraestructura). Ejecuta cada paso a mano la
# primera vez; necesita una cuenta de Tailscale.
set -eu
# 1. Instalar (script oficial) y entrar en la red de Tailscale.
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up
# 2. (Opcional) Que el móvil llegue también a las placas de la red
#    de casa: la Pi anuncia la subred. Hay que aprobar la ruta en
#    la consola de administración y activar el reenvío de IP.
echo 'net.ipv4.ip_forward = 1' | \
  sudo tee /etc/sysctl.d/99-tailscale.conf
sudo sysctl -p /etc/sysctl.d/99-tailscale.conf
sudo tailscale set --advertise-routes=192.168.1.0/24
# 3. (Opcional) Certificado HTTPS para el nombre de la Pi en
#    ts.net (Let's Encrypt, 90 días; renuévalo tú). Lo usan la PWA
#    y el listener wss:// de Mosquitto.
NOMBRE=$(tailscale status --json | python3 -c \
  'import json,sys; print(json.load(sys.stdin)["Self"]["DNSName"])')
sudo tailscale cert "${NOMBRE%.}"
