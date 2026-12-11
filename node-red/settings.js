// Capítulo 63 — Ajustes de Node-RED 5.0.10 para los flujos del libro.
// Va en la carpeta de usuario (/data en Docker, ~/.node-red en un
// PC). Nada secreto aquí: todo llega por variables de entorno.
module.exports = {
    flowFile: "flows.json",
    flowFilePretty: true,     // JSON con sangría: diffs legibles
    // Cifra flows_cred.json. Sin ella, Node-RED genera una clave y
    // la guarda en .config.runtime.json: si pierdes ese archivo,
    // pierdes las credenciales.
    credentialSecret: process.env.NODE_RED_CLAVE_CREDENCIALES,
    uiPort: process.env.PORT || 1880,
    // El editor y la API de administración, con usuario y clave.
    // El hash se genera con «node-red admin hash-pw».
    adminAuth: process.env.NODE_RED_HASH_ADMIN ? {
        type: "credentials",
        users: [{ username: "admin",
                  password: process.env.NODE_RED_HASH_ADMIN,
                  permissions: "*" }],
    } : undefined,
    // Contexto en memoria por defecto y en archivo si se pide
    // («file»): el global «ordenes» sobrevive así a un reinicio.
    // El almacén en archivo escribe en /data/context cada 30 s.
    contextStorage: {
        default: { module: "memory" },
        file: { module: "localfilesystem" },
    },
    // Proyectos: los flujos en un repositorio git desde el editor.
    editorTheme: {
        projects: { enabled: process.env.NODE_RED_PROYECTOS === "1" },
    },
    // Cuánto puede tardar como máximo un nodo function (0: sin tope).
    functionTimeout: 5,
    logging: { console: { level: "info", metrics: false,
                          audit: false } },
};
