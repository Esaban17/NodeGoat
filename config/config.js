const _ = require("underscore");
const path = require("path");
const util = require("util");

const finalEnv = process.env.NODE_ENV || "development";

const allConf = require(path.resolve(__dirname + "/../config/env/all.js"));
const envConf = require(path.resolve(__dirname + "/../config/env/" + finalEnv.toLowerCase() + ".js")) || {};

const config = { ...allConf, ...envConf };

console.log(`Current Config:`);
// Los secretos no se escriben en los logs.
// Todo secreto nuevo de la configuración debe agregarse a esta lista de campos redactados.
console.log(util.inspect({ ...config, cookieSecret: "[redacted]", cryptoKey: "[redacted]", zapApiKey: "[redacted]" }, false, null));

module.exports = config;
