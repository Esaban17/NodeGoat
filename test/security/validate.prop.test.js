"use strict";

// Propiedades de app/security/validate.js. Invariante I1: toPercent(x) es NaN o un entero en [0,99]
// y nunca ejecuta código. fast-check no es dependencia del repo: el job `sast` (devsecops.yml) lo
// instala fuera del árbol y lo expone con NODE_PATH. En local (Node >= 18):
//   NODE_PATH="<dir>/node_modules" node --test test/security/validate.prop.test.js
const test = require("node:test");
const assert = require("node:assert/strict");
const { inspect } = require("node:util");
const fc = require("fast-check");
const { toPercent } = require("../../app/security/validate");

const RUNS = { numRuns: 1000 };
const DIGITS = "0123456789".split("");

const isPercent = n => Number.isNaN(n) || (Number.isInteger(n) && n >= 0 && n <= 99);
// Oráculo independiente de la regex del módulo: ¿son exactamente 1 o 2 dígitos ASCII?
const isOneOrTwoDigits = s => (s.length === 1 || s.length === 2) && s.split("").every(c => DIGITS.includes(c));

// Todo lo que puede llegar en req.body (JSON o urlencoded): primitivos, arrays, objetos,
// objetos sin prototipo, valores "boxed", bigint, etc.
const anyValue = fc.oneof(
    fc.anything({
        withBoxedValues: true, withMap: true, withSet: true, withObjectString: true, withNullPrototype: true,
        withBigInt: true, withDate: true, withTypedArray: true, withSparseArray: true
    }),
    fc.string({ unit: "binary" })
);

// Strings cercanas a lo válido: basura corta + 0..3 dígitos + basura corta.
const junk = fc.string({ unit: "binary", maxLength: 2 });
const digits = fc.array(fc.constantFrom(...DIGITS), { maxLength: 3 }).map(a => a.join(""));
const anyString = fc.oneof(
    fc.string({ unit: "binary" }),
    fc.tuple(junk, digits, junk).map(parts => parts.join(""))
);

// Payloads de JavaScript válido que, si se evaluaran, dejarían un rastro observable en `global`.
const PWNED = "__toPercentEjecutado";
const SET = `global.${PWNED}`;
const payloads = fc.tuple(
    fc.constantFrom(
        n => `${SET} = ${n}`,
        n => `(${SET} = ${n})`,
        n => `${n}; ${SET} = ${n}`,
        n => `${n} + (${SET} = ${n})`,
        n => `[${SET} = ${n}][0]`,
        n => `(() => { ${SET} = ${n}; return ${n}; })()`
    ),
    fc.integer({ min: 0, max: 99 })
).map(([build, n]) => build(n));

test("I1: toPercent(x) es NaN o un entero en [0,99] para cualquier valor, y nunca lanza", () => {
    fc.assert(fc.property(anyValue, x => isPercent(toPercent(x))), RUNS);
});

test("I1: una string es válida solo si son 1 o 2 dígitos (y entonces devuelve su valor); el resto da NaN", () => {
    fc.assert(fc.property(anyString, s => {
        const n = toPercent(s);
        return isOneOrTwoDigits(s) ? n === Number(s) : Number.isNaN(n);
    }), RUNS);
});

test("I1: para todo n en [0,99], toPercent(String(n)) === n", () => {
    for (let n = 0; n <= 99; n++) {
        assert.equal(toPercent(String(n)), n);
        assert.equal(toPercent(String(n).padStart(2, "0")), n);
    }
});

test("I1: toPercent nunca ejecuta código: ningún payload deja rastro y todos dan NaN", () => {
    delete global[PWNED];
    fc.assert(fc.property(payloads, p => {
        const n = toPercent(p);
        const ejecutado = PWNED in global;
        delete global[PWNED];
        return Number.isNaN(n) && !ejecutado;
    }), RUNS);
});

test("I1: ejemplos concretos, con el proceso vivo después de process.exit(1)", () => {
    const rechazadas = [
        // La primera es process.exit(1): si se evaluara, el proceso terminaría aquí.
        "process.exit(1)", "1+1", "res.end('x')", "10abc", "1e1", "0x10", " 5", "5 ", "10\n", "-1", "+5", "5.5",
        "100", "",
        "١٢", "１２" // dígitos árabe-índicos y de ancho completo: \d solo acepta ASCII
    ];
    for (const s of rechazadas) assert.ok(Number.isNaN(toPercent(s)), inspect(s));

    // bodyParser.json() puede entregar cualquier tipo: solo se acepta un string.
    const noStrings = [
        10, 0, 5.5, NaN, Infinity, true, null, undefined, ["10"], [10], { a: "10" },
        { toString: () => "10" }, { valueOf: () => 10 }, Object("10"), Symbol("10"), () => "10",
        Object.create(null)
    ];
    for (const v of noStrings) assert.ok(Number.isNaN(toPercent(v)), inspect(v));

    assert.equal(toPercent("0"), 0);
    assert.equal(toPercent("07"), 7);
    assert.equal(toPercent("99"), 99);
});
