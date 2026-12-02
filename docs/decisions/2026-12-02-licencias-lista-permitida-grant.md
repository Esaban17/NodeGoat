# Gate de licencias por lista permitida (Grant 0.8), no por lista de rechazo GPL/AGPL/SSPL

- **Estado**: Aceptada. Reemplaza la fila "Licencias (Grant)" de [gates-trinquete-con-linea-base](./2026-12-02-gates-trinquete-con-linea-base.md) y lo que [herramientas-por-etapa](./2026-12-02-herramientas-por-etapa.md) y el spec dicen sobre "bloquear GPL, AGPL o SSPL".
- **Fecha**: 2026-12-02
- **Feature / PR**: ssdlc-nodegoat · (PR G1)
- **Decidió**: usuario (propuesta por el equipo durante la implementación del pipeline; validada el 2026-12-02)

## Contexto
El spec y los ADRs previos piden que el gate de licencias bloquee GPL, AGPL o SSPL (`.grant.yaml` con *deny*). Grant 0.8.0 (la versión fijada) no admite lista de rechazo: su configuración solo tiene `allow` y rechaza toda licencia que no esté en ella.

Además, el SBOM sale de `package-lock.json` (lockfile v2), y el lockfile solo declara la licencia de una parte de los paquetes. En el run "antes" (`security/reportes/antes/grant.json`), Grant evaluó **384** paquetes y solo **67** traen licencia (**317** aparecen como `unlicensed`). Los 67 coinciden con las entradas de runtime del lockfile que tienen el campo `license`. Los 504 campos `license` del lockfile corresponden sobre todo a devDependencies, que Syft no incluye en el SBOM.

## Decisión
El gate de licencias usa una **lista permitida**: MIT, ISC, Apache-2.0, BSD-2-Clause, BSD-3-Clause, 0BSD, CC0-1.0 y Unlicense. Bloquea cualquier licencia detectada fuera de esa lista, lo que incluye GPL, LGPL, AGPL y SSPL. `require-license: false`, de modo que los paquetes sin licencia declarada no bloquean. Las excepciones van en `ignore-packages` de `.grant.yaml`, con su justificación.

## Por qué
- Es lo único que Grant 0.8.0 permite. Con esta lista, GPL, LGPL, AGPL y SSPL quedan bloqueadas (se verificó con un SBOM de prueba).
- Es más estricta que la lista de rechazo: una licencia que nadie revisó no pasa en silencio.
- Reutiliza el mismo SBOM que Grype y Dependency-Track, sin otro paso de instalación.

## Alternativas descartadas
- **`trivy fs --scanners license` sobre `node_modules`** (el respaldo que proponía el spec). El spec lo reservaba para el caso en que Grant no leyera las licencias del SBOM, y Grant sí las lee (los 67 paquetes). Además exige `npm ci --omit=dev --ignore-scripts` dentro del job, lo que suma tiempo, red y un segundo inventario de dependencias distinto del SBOM. Su ventaja es que leería el `package.json` de cada paquete instalado y vería más licencias. Si la baja cobertura del lockfile se vuelve un problema, es el primer cambio a evaluar.
- **Quedarse en Grant y emular la lista de rechazo:** no hay forma de hacerlo con la configuración de 0.8.0.

## Consecuencias
- También bloquea licencias permisivas o débiles que todavía no se revisaron (MPL-2.0, CC-BY-4.0, Python-2.0, BlueOak, etc.). Si una dependencia nueva trae una de ellas, hay que añadirla a `allow` o a `ignore-packages` en un PR con su justificación.
- La propia app (`owasp-nodejs-goat`) es una excepción en `ignore-packages`: `package.json` declara `"Apache 2.0"`, que no tiene formato SPDX y Grant no la reconoce. Se elimina cuando un PR cambie ese campo a `Apache-2.0`.
- Cobertura parcial: solo se evalúan los 67 de 384 paquetes (17 %) que declaran licencia en el lockfile. Los otros 317 no bloquean y no se sabe qué licencia tienen. Esta limitación queda escrita en `security/politica-de-bloqueo.md`.
- Si una versión futura de Grant admite *deny*, esta decisión se revisa.
