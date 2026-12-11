// Capítulo 78, proyecto 78a: decodificador de la posición para la
// consola de The Things Network (Payload formatters → Uplink →
// Custom JavaScript). 11 bytes en big endian, como rastreador/carga.py.
function int24(b, i) {
  var v = (b[i] << 16) | (b[i + 1] << 8) | b[i + 2];
  return v & 0x800000 ? v - 0x1000000 : v;
}

function decodeUplink(input) {
  var b = input.bytes;
  if (b.length !== 11) {
    return { errors: ["se esperaban 11 bytes y llegan " + b.length] };
  }
  var alt = (b[6] << 8) | b[7];
  if (alt & 0x8000) alt -= 0x10000;
  var ban = b[10];
  return {
    data: {
      lat: int24(b, 0) * 90 / 8388608,
      lon: int24(b, 3) * 180 / 8388608,
      alt_m: alt,
      vel_kmh: b[8],
      bateria_v: (2000 + 10 * b[9]) / 1000,
      fijo: (ban & 1) !== 0,
      fuera: (ban & 2) !== 0,
      movimiento: (ban & 4) !== 0,
      alarma: (ban & 8) !== 0,
      sats: ban >> 4
    }
  };
}

if (typeof module !== "undefined") {
  module.exports = { decodeUplink: decodeUplink };
}
