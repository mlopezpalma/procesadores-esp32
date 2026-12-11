// Protocolo del mando BLE del robot 75a: los mismos UUID y bytes que
// src/mando_ble.cpp y que python/robot/protocolo_ble.py.
//   orden  (3 B): tipo, v en cm/s (int8), w en 0,05 rad/s (int8)
//   estado (8 B): estado, motivo, v mm/s (int16 LE), láser mm
//                 (uint16 LE, 65535 = nada), batería mV (uint16 LE)
export const RAIZ = "-5c1e-4b8a-9d3f-2e6b0c4a8f15";
export const SERVICIO = "7a740001" + RAIZ;
export const ORDEN = "7a740002" + RAIZ;
export const ESTADO = "7a740003" + RAIZ;
export const TIPOS = { mando: 0, parar: 1, manual: 2, auto: 3,
                       rearmar: 4 };
export const ESTADOS = ["espera", "manual", "sigue la línea",
                        "busca la línea", "obstáculo", "persona",
                        "fallo"];
export const MOTIVOS = ["", "vuelco", "batería baja", "láser mudo",
                        "cámara muda", "radar mudo"];

const recorta = (x) => Math.max(-127, Math.min(127, Math.round(x)));

// v en m/s y w en rad/s → 3 bytes de la característica «orden»
export function codificarOrden(tipo, v = 0, w = 0) {
  const b = new Uint8Array(3);
  b[0] = TIPOS[tipo];
  b[1] = recorta(v * 100) & 0xff;
  b[2] = recorta(w / 0.05) & 0xff;
  return b;
}

// DataView de 8 bytes de la característica «estado» → objeto
export function decodificarEstado(vista) {
  const d = vista.getUint16(4, true);
  return {
    estado: vista.getUint8(0),
    nombre: ESTADOS[vista.getUint8(0)] ?? "?",
    motivo: MOTIVOS[vista.getUint8(1)] ?? "?",
    v: vista.getInt16(2, true) / 1000,
    dObst: d === 65535 ? null : d / 1000,
    bateria: vista.getUint16(6, true) / 1000,
  };
}

// Joystick: desplazamiento (dx, dy) en [-1, 1] → (v, w). Arriba es
// adelante y la derecha gira a la derecha (w negativa).
export function joystick(dx, dy, vMax = 0.3, wMax = 3.0) {
  return { v: -dy * vMax, w: -dx * wMax };
}
