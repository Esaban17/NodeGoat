// default app configuration
const crypto = require("crypto");
const port = process.env.PORT || 4000;
let db = process.env.MONGODB_URI || "mongodb://localhost:27017/nodegoat";

// Secretos desde el entorno; si faltan, un valor aleatorio por proceso (nunca un valor fijo en el repo).
// Con el aleatorio, las sesiones (MemoryStore) se invalidan al reiniciar.
const randomSecret = () => crypto.randomBytes(32).toString("hex");

module.exports = {
    port,
    db,
    cookieSecret: process.env.COOKIE_SECRET || randomSecret(),
    cryptoKey: process.env.CRYPTO_KEY || randomSecret(),
    cryptoAlgo: "aes256",
    hostName: "localhost",
    environmentalScripts: []
};

