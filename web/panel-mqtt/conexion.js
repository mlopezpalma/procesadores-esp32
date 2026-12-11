// Conecta el panel al broker con MQTT.js. El objeto «mqtt» se pasa
// como argumento: en el navegador es el global que carga la etiqueta
// <script> y en las pruebas de node es el mismo archivo cargado a
// mano. Así se prueba el código real contra un Mosquitto real.
import { SUSCRIPCIONES, temaOrden } from "./placas.js";

export function conectar(mqtt, cfg, eventos, extra = {}) {
  const cliente = mqtt.connect(cfg.url, {
    clientId: "panel-" + Math.random().toString(16).slice(2, 10),
    username: cfg.usuario || undefined,
    password: cfg.clave || undefined,
    clean: true,              // el panel no necesita sesión guardada
    keepalive: 30,            // s; PINGREQ si no hay tráfico
    reconnectPeriod: 2000,    // ms entre reintentos de MQTT.js
    connectTimeout: 5000,
    ...extra,
  });
  cliente.on("connect", () => {
    cliente.subscribe(SUSCRIPCIONES, { qos: 1 }, (err) => {
      if (err) eventos.error?.(err);
      else eventos.conectado?.();
    });
  });
  cliente.on("message", (tema, carga) =>
    eventos.mensaje?.(tema, carga.toString()));
  cliente.on("reconnect", () => eventos.estado?.("reconectando"));
  cliente.on("close", () => eventos.estado?.("desconectado"));
  cliente.on("error", (e) => eventos.error?.(e));
  return {
    cliente,
    // Orden al relé: QoS 1 y sin retener (una orden vieja retenida
    // se ejecutaría otra vez al reiniciar la placa).
    ordenar(placa, valor) {
      cliente.publish(temaOrden(placa), valor, { qos: 1,
                                                 retain: false });
    },
    cerrar() { cliente.end(true); },
  };
}
