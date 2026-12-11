// Service worker de la PWA. Guarda la «cáscara» (HTML, CSS, JS e
// iconos) para que la aplicación abra sin red. Los datos no pasan
// por aquí: llegan por WebSocket, y el service worker no ve los
// WebSocket.
const VERSION = "placas-v1";       // cámbiala al publicar cambios
const MQTTJS = "https://unpkg.com/mqtt@5.17.0/dist/mqtt.min.js";
const CASCARA = [
  "./", "index.html", "app.js", "manifest.webmanifest",
  "iconos/icono-192.png", "iconos/icono-512.png",
  "../comun/estilo.css", "../comun/formato.js",
  "../comun/historial.js", "../panel-mqtt/placas.js",
  "../panel-mqtt/conexion.js", "../panel-mqtt/vista.js", MQTTJS,
];

// Qué hacer con cada petición GET:
//   «cache-primero»: archivos con versión fija, que nunca cambian;
//   «cache-y-red»: lo nuestro; se sirve la copia y se actualiza;
//   «red»: todo lo demás, sin guardar nada.
function estrategia(url, origen) {
  if (url.href === MQTTJS) return "cache-primero";
  if (url.origin === origen) return "cache-y-red";
  return "red";
}

self.addEventListener("install", (ev) => {
  ev.waitUntil(caches.open(VERSION)
    .then((c) => c.addAll(CASCARA))
    .then(() => self.skipWaiting()));
});

// Al activar una versión nueva se borran las cachés viejas.
self.addEventListener("activate", (ev) => {
  ev.waitUntil(caches.keys()
    .then((ks) => Promise.all(ks.filter((k) => k !== VERSION)
      .map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", (ev) => {
  const pet = ev.request;
  if (pet.method !== "GET") return;
  const e = estrategia(new URL(pet.url), self.location.origin);
  if (e === "red") return;          // el navegador la hace solo
  ev.respondWith(caches.open(VERSION).then(async (cache) => {
    const guardada = await cache.match(pet);
    if (guardada && e === "cache-primero") return guardada;
    const deRed = fetch(pet).then((r) => {
      if (r.ok) cache.put(pet, r.clone());
      return r;
    });
    return guardada ?? deRed;       // sin copia: espera a la red
  }));
});
