// El panel real (placas.js y conexion.js) con el MQTT.js real,
// contra un Mosquitto por WebSocket. Lo lanza test_web.py:
//   node pruebas/panel_broker.js <mqtt.min.js> <url ws>
// Imprime LISTO al suscribirse; cuando recibe la temperatura n=4
// manda «ON» al relé, imprime el estado en JSON y termina.
import { readFileSync } from "node:fs";
import { aplicarMensaje } from "../panel-mqtt/placas.js";
import { conectar } from "../panel-mqtt/conexion.js";

const [archivo, url] = process.argv.slice(2);
// El archivo es la versión de navegador: se le hace creer que lo
// está, y usa el WebSocket que node trae de serie.
globalThis.window = globalThis;
globalThis.document = {};
(0, eval)(readFileSync(archivo, "utf8") + "\nglobalThis.mqtt=mqtt;");

const placas = new Map();
const enlace = conectar(globalThis.mqtt, { url }, {
  conectado: () => console.log("LISTO"),
  error: (e) => { console.error(e.message); process.exit(2); },
  mensaje: (tema, texto) => {
    const id = aplicarMensaje(placas, tema, texto, Date.now());
    const p = id && placas.get(id);
    if (p && p.n === 4) {
      enlace.ordenar(id, "ON");
      const { historial, ...resto } = p;
      console.log(JSON.stringify({ id, ...resto,
                                   muestras: historial.datos.length }));
      setTimeout(() => { enlace.cerrar(); process.exit(0); }, 300);
    }
  },
}, { timerVariant: "native" });   // node no tiene Web Workers
setTimeout(() => process.exit(3), 10000);
