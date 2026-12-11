// Telegram: el nodo «telegram sender» espera en msg.payload el chat,
// el tipo y el contenido. El chat sale de una variable de entorno:
// ni el token del bot ni el chat se escriben en el flujo.
const chat = env.get("TELEGRAM_CHAT");
if (!chat) {
    node.warn("TELEGRAM_CHAT vacío: no se manda el aviso");
    return null;
}
msg.payload = { chatId: chat, type: "message", content: msg.payload };
return msg;
