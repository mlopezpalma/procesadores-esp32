// Panel en vivo: abre un WebSocket con la placa, pinta cada estado
// que llega y envía {"led": true|false} al pulsar el botón.
let ws, led = false;
const rssis = [];

function conectar() {
  ws = new WebSocket(`ws://${location.host}/ws`);
  ws.onopen = () => { texto("conexion", "en vivo"); };
  ws.onclose = () => {
    texto("conexion", "sin conexión; reintento en 2 s");
    setTimeout(conectar, 2000);
  };
  ws.onmessage = (ev) => pintar(JSON.parse(ev.data));
}

function texto(id, t) { document.getElementById(id).textContent = t; }

function pintar(e) {
  texto("placa", e.placa);
  texto("uptime", `${e.uptime_s} s`);
  texto("rssi", `${e.rssi} dBm`);
  texto("temp", `${e.temperatura.toFixed(1)} °C`);
  texto("clientes", e.clientes_ws);
  led = e.led;
  document.getElementById("boton").className = led ? "encendido" : "";
  rssis.push(e.rssi);
  if (rssis.length > 120) rssis.shift();     // último minuto
  grafica();
}

function grafica() {
  const c = document.getElementById("grafica").getContext("2d");
  c.clearRect(0, 0, 300, 100);
  c.beginPath();
  rssis.forEach((r, i) => {
    const y = 100 * (-30 - r) / 60;           // de -30 a -90 dBm
    i ? c.lineTo(i * 2.5, y) : c.moveTo(0, y);
  });
  c.stroke();
}

document.getElementById("boton").onclick = () => {
  if (ws.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify({ led: !led }));
  }
};
conectar();
