# minimist 0.0.10, que llega por swig, queda como excepción en la línea base de Grype

- **Estado**: Aceptada
- **Fecha**: 2026-12-02
- **Feature / PR**: ssdlc-nodegoat · G7 (quitar `forever`) · (PR G7)
- **Decidió**: equipo

## Contexto
G7 quitó `forever` de `package.json` (commit `493a199`): 108 entradas eliminadas del lockfile y 230 que quedan solo como dependencias de desarrollo, fuera del SBOM de runtime. El criterio G7-AC2 pedía además que el SBOM no contuviera `optimist`, pero `optimist@0.6.1` y `minimist@0.0.10` siguen en el SBOM de runtime porque no los traía solo `forever`:

```
swig@1.4.2 (package.json:21, runtime) → optimist@0.6.1 ("~0.6") → minimist@0.0.10 ("~0.0.1")
```

`minimist@0.0.10` tiene GHSA-xvch-5gv4-984h (prototype pollution), CRITICAL **con corrección** en minimist. Por eso dispara el gate de Grype (`--only-fixed --fail-on critical`) si no está en la línea base o en el VEX. swig no tiene versión nueva (está abandonado), así que la corrección no llega por la vía normal de actualizar el padre.

## Decisión
GHSA-xvch-5gv4-984h en `minimist@0.0.10` se acepta como **excepción en `.grype.yaml`**. No se fuerza la versión con `overrides` y no se reemplaza swig en este proyecto. G7-AC2 se enmienda para excluir expresamente `optimist@0.6.1` y `minimist@0.0.10`.

## Por qué
El código vulnerable no se carga en runtime. Se verificó en el tarball publicado de `swig@1.4.2` (`npm pack swig@1.4.2`, shasum `4085ca0453369104b5d483e2841b39b7ae1aaba5`, el mismo que fija `package-lock.json` como `sha1-QIXKBFM2kQS11IPihBs5t64aq6U=`):

- `grep -rn optimist` en el paquete solo da `package.json:22` (la dependencia), `bin/swig.js:5` (`optimist = require('optimist'),`) y `bin/swig.js:13` (`argv = optimist`). Es decir, solo el CLI usa optimist.
- `package.json:41` declara `"main": "index"`. `index.js:1` es `module.exports = require('./lib/swig');`, y `lib/` no requiere `optimist` ni `bin/`.
- La app solo usa swig como motor de plantillas: `server.js:9` (`require("swig")`), `server.js:116` (`consolidate.swig`) y `server.js:135` (`swig.setDefaults`). Nada invoca el CLI: no aparece en los scripts de `package.json`, ni en el `Procfile` (`web: node server.js`), ni en `infra/Dockerfile` o en el `command` de `infra/docker-compose.yml` (`node artifacts/db-reset.js && npm start`). El único `child_process` del repo es el de `Gruntfile.js`, que es una herramienta de desarrollo y no llama a swig.

Con este análisis de alcanzabilidad, el caso también calificaría para una declaración VEX `not_affected` (`vulnerable_code_not_in_execute_path`), que la política admite como vía de excepción. Se elige la línea base porque es lo más simple y coherente con lo existente:

- La entrada ya estaba en `.grype.yaml` con este destino previsto ("si sigue tras quitar forever, queda como excepción de swig"). Solo cambia su justificación: el diff es mínimo y no toca otro archivo.
- El VEX también lo consume Trivy en el job `iac`. Tocarlo amplía el alcance del cambio sin cambiar el resultado de ningún gate.
- El CLI de swig sí está en la imagen (`node_modules/.bin/swig`). La línea base deja la entrada visible, con su motivo de revisión, en el mismo archivo que el resto de la deuda de Grype.

## Alternativas descartadas
- **Quitar o reemplazar swig** (por ejemplo, Nunjucks): obliga a reescribir todas las vistas de `app/views` y cambia el comportamiento que el pentest y el tutorial de NodeGoat esperan (XSS por `autoescape: false`). Está fuera del alcance del proyecto.
- **`overrides` de minimist** a 0.2.4 o superior (la primera versión corregida según Grype): requiere npm ≥ 8, arriesga romper el CLI de swig (optimist 0.6 declara `minimist ~0.0.1`, y 0.2.4 queda fuera de ese rango) y no aporta nada en runtime, porque ese código no se carga.
- **Mantenerlo como "deuda" sin fecha**: no hay grupo que lo resuelva, así que sería una excepción disfrazada de deuda.

## Consecuencias
- La entrada queda en `.grype.yaml` y en la tabla "Excepciones vigentes" de `security/politica-de-bloqueo.md` como "excepción (swig)". Se revisa cuando se migre el motor de plantillas, o si algún día se ejecuta el CLI de swig en el contenedor o en CI.
- Si un PR agrega otra vía de entrada a `minimist@0.0.10` que sí se cargue en runtime, la excepción deja de valer: hay que corregirla o rehacer este análisis.
- Si se prefiere declararlo en el VEX, la entrada sale de `.grype.yaml` en el mismo PR (nunca en los dos sitios).
