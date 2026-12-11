// Panel: «libro/<id>/rele» (ON | OFF, retenido) → true | false para
// que el interruptor muestre el estado real de la placa de PLACA.
const placa = msg.topic.split("/")[1];
if (placa !== env.get("PLACA")) return null;
msg.payload = msg.payload === "ON";
return msg;
