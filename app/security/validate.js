"use strict";

// Validadores de entrada. Sin dependencias; nunca evalúan lo que reciben.

// Porcentaje: solo un string de 1 o 2 dígitos ASCII (0..99) -> entero; cualquier otra cosa -> NaN.
// El typeof va primero: bodyParser.json() puede entregar objetos o arrays, y la regex los convertiría a string.
const toPercent = value => {
    if (typeof value !== "string" || !/^\d{1,2}$/.test(value)) return NaN;
    return parseInt(value, 10);
};

module.exports = { toPercent };
