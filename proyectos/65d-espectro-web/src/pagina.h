// Página del analizador: abre un WebSocket y dibuja en un lienzo las
// 32 bandas que llegan en cada mensaje binario (un byte por banda:
// dBFS + 100, de 0 a 100).
#pragma once
const char PAGINA[] = R"HTML(<!doctype html>
<html lang="es"><meta charset="utf-8">
<meta name="viewport" content="width=device-width">
<title>Espectro del ESP32</title>
<body style="background:#111;color:#ddd;font-family:sans-serif">
<h3>Espectro (50 Hz - 20 kHz, -100 a 0 dBFS)</h3>
<canvas id="c" width="640" height="300"></canvas>
<p id="e">conectando...</p>
<script>
const c = document.getElementById('c'), g = c.getContext('2d');
const ws = new WebSocket('ws://' + location.host + '/ws');
ws.binaryType = 'arraybuffer';
ws.onopen = () => document.getElementById('e').textContent = 'en vivo';
ws.onmessage = (m) => {
  const b = new Uint8Array(m.data), w = c.width / b.length;
  g.fillStyle = '#111'; g.fillRect(0, 0, c.width, c.height);
  g.fillStyle = '#6c6';
  b.forEach((v, k) => {
    const h = v / 100 * c.height;
    g.fillRect(k * w + 1, c.height - h, w - 2, h);
  });
};
</script></body></html>)HTML";
