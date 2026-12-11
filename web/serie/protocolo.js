// Protocolo de texto entre la página y el proyecto 59a: una línea
// por mensaje, terminada en \n.
//   placa → página: {"t":12345,"adc":2048,"mv":1650,"led":0}
//                   {"chip":"ESP32-S3","periodo":100}  (respuesta)
//                   {"error":"…"}
//   página → placa: LED 1 | LED 0 | PERIODO 200 | INFO

export const PERIODO_MIN = 20, PERIODO_MAX = 5000;    // ms

export function ordenLed(encendido) {
  return encendido ? "LED 1\n" : "LED 0\n";
}

export function ordenPeriodo(ms) {
  const n = Math.round(Number(ms));
  if (!Number.isFinite(n) || n < PERIODO_MIN || n > PERIODO_MAX) {
    throw new RangeError(
      `periodo entre ${PERIODO_MIN} y ${PERIODO_MAX} ms`);
  }
  return `PERIODO ${n}\n`;
}

// Clasifica una línea: medida, información, error o texto suelto
// (lo que imprime el arranque del chip antes de nuestro programa).
export function analizar(linea) {
  if (!linea.startsWith("{")) return { tipo: "texto", linea };
  let m;
  try { m = JSON.parse(linea); } catch {
    return { tipo: "texto", linea };
  }
  if (typeof m.error === "string") return { tipo: "error", ...m };
  if (Number.isFinite(m.t) && Number.isFinite(m.mv)) {
    return { tipo: "medida", t: m.t, adc: m.adc, mv: m.mv,
             led: m.led === 1 };
  }
  if (typeof m.chip === "string") return { tipo: "info", ...m };
  return { tipo: "texto", linea };
}

// Filtros de requestPort(): el navegador solo ofrece estos puertos.
// VID de Espressif (USB-Serial/JTAG y TinyUSB), Silicon Labs
// (CP210x) y WCH (CH340, CH9102); ver el capítulo de USB.
export const FILTROS_USB = [
  { usbVendorId: 0x303a }, { usbVendorId: 0x10c4 },
  { usbVendorId: 0x1a86 },
];
