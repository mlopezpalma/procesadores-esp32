// Solución 63.13: aviso por placa con tres estados (normal, alto y
// muy alto) y histéresis en cada frontera. Solo avisa al cambiar
// de estado. Umbrales en las propiedades del subflujo.
const subir = [Number(env.get("ALTO")), Number(env.get("MUY_ALTO"))];
const h = Number(env.get("HISTERESIS"));
const nombres = ["normal", "alto", "muy alto"];
const placa = msg.topic.split("/")[1] || msg.topic;
const t = msg.payload && msg.payload.temp;
if (!Number.isFinite(t)) return null;
const estados = context.get("estados") || {};
let e = estados[placa] || 0;
const antes = e;
while (e < 2 && t > subir[e]) e++;            // sube de golpe
while (e > 0 && t < subir[e - 1] - h) e--;    // baja con margen
estados[placa] = e;
context.set("estados", estados);
if (e === antes) return null;
return { topic: `Aviso de ${placa}`, placa: placa,
         payload: `${placa}: ${t} °C, estado ${nombres[e]}` };
