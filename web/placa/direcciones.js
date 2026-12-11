// ¿Dónde está la placa? Si la página la sirve el ESP32, en el
// mismo sitio que la página. Si la abres desde el PC mientras la
// desarrollas, con ?placa=192.168.1.50 en la URL: así no hay que
// subir LittleFS para cada cambio.

export function direcciones(loc) {
  const p = new URLSearchParams(loc.search).get("placa");
  if (p !== null && !/^[\w.-]+(:\d+)?$/.test(p)) {
    throw new Error("parámetro placa no válido");
  }
  const anfitrion = p ?? loc.host;
  return {
    api: `http://${anfitrion}/api`,
    ws: `ws://${anfitrion}/ws`,
    remota: p !== null,       // otra máquina: la placa manda CORS
  };
}

// Mensaje del WebSocket de 59c → valores para la página, o null.
export function analizarEstado(texto) {
  let m;
  try { m = JSON.parse(texto); } catch { return null; }
  if (!Number.isFinite(m.t) || typeof m.led !== "boolean") return null;
  return { t: m.t, temp: Number.isFinite(m.temp) ? m.temp : null,
           rssi: m.rssi ?? null, led: m.led,
           clientes: m.clientes ?? 0 };
}
