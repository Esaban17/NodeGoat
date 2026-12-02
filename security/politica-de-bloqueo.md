# Política de bloqueo del pipeline

Aplica a todo pull request hacia `main` (workflow [`devsecops.yml`](../.github/workflows/devsecops.yml); detalle
técnico en [`pipeline.md`](pipeline.md)). Principio (ADR `gates-trinquete-con-linea-base`): **se bloquea lo
nuevo**; la deuda que NodeGoat ya trae vive en una línea base explícita por herramienta, cada entrada con su
justificación y su destino, y esa línea base **solo decrece**. Ningún gate usa `|| true` ni se marca como
informativo para pasar.

## Gates por herramienta

| Gate (job) | Bloquea (código ≠ 0) | Avisa (no bloquea) | Línea base | Excepción |
|---|---|---|---|---|
| Secretos (`secretos`, Gitleaks) | cualquier secreto detectado fuera de `.gitleaksignore` y de la allowlist de rutas | — | `.gitleaksignore` (fingerprint `/src/<archivo>:<regla>:<línea>`) + allowlist de rutas `security/reportes/` y `security/sbom/` en `.gitleaks.toml` | PR que añade el fingerprint con un comentario de justificación y destino; la allowlist de rutas no se amplía |
| SAST (`sast`, Semgrep) | hallazgo **nuevo** de severidad ERROR respecto del commit base del PR; regla propia de `.semgrep/` que no pasa su test | hallazgos WARNING/INFO y los ERROR ya presentes en la base (quedan en `semgrep.sarif`) | `--baseline-commit` = SHA base del PR (sin archivo) | No hay lista de excepciones: se corrige el código. Un falso positivo se discute en el PR y se ajusta la regla propia con su fixture |
| SCA vulnerabilidades (`sca`, Grype) | CRITICAL **con corrección disponible** (`--only-fixed --fail-on critical`) que no esté en `.grype.yaml` ni marcado `not_affected` en el VEX | todo lo demás (HIGH, sin corrección, etc.) queda en `grype.json` | `.grype.yaml` (vulnerabilidad + paquete exacto + `reason`) y `security/vex/nodegoat.openvex.json` | PR que añade la entrada con justificación y grupo destino, o una declaración VEX con análisis de alcanzabilidad |
| SCA licencias (`sca`, Grant) | licencia detectada fuera de la **lista permitida** (MIT, ISC, Apache-2.0, BSD-2/3-Clause, 0BSD, CC0-1.0, Unlicense): GPL, LGPL, AGPL, SSPL y también cualquier otra no revisada (MPL, CC-BY…). Grant 0.8 no admite lista de rechazo (ADR `licencias-lista-permitida-grant`) | paquetes sin licencia declarada en el lockfile: no bloquean (en el run "antes", 317 de 384; solo se evalúan 67. Tras G7, 126 de 127: las 66 entradas de runtime del lockfile con campo `license` eran de la cadena de `forever`, y solo queda con licencia la propia app, que está exceptuada) | `ignore-packages` de `.grant.yaml` | PR que añade el paquete (o la licencia a `allow`) con justificación |
| IaC (`iac`, Checkov) | check fallido sobre `infra/` (Dockerfile; el framework `ansible` está habilitado, pero el repo no tiene playbooks) que no esté en `soft-fail-on` | checks en `soft-fail-on` (buenas prácticas menores) | `skip-check` de `.checkov.yaml` (deuda con plan y grupo) | PR que añade el ID con comentario; `skip-check` solo para deuda con destino |
| Imagen (`iac`, Trivy) | HIGH o CRITICAL **con corrección** en paquetes del SO de la imagen construida | librerías npm y secretos de la imagen (en `trivy-image.json`; las librerías las bloquea Grype y los secretos Gitleaks) | `.trivyignore.yaml` (`id` + `statement`) y el mismo VEX | PR que añade la entrada con `statement` |
| DAST (`dast`, ZAP) | prueba de humo de login rota; alerta del baseline cuya regla está en FAIL en `.zap/rules.tsv`; ZAP AF que no verifica el login de `user1` (pruebas `stats.auth.success` y `stats.auth.state.loggedin` del plan → `zap.sh` sale con 1) o que no llega a `/profile` | reglas en WARN (`-I`), incluidas las reglas nuevas que ZAP incorpora al actualizar complementos (no están en `rules.tsv` → WARN); las alertas del AF autenticado (solo reporte) | `.zap/rules.tsv` (WARN/IGNORE con comentario; criterio en el ADR `zap-reglas-que-disparan-en-warn`) | PR que pasa una regla a WARN con justificación; las correcciones la devuelven a FAIL |

Los mensajes de cada gate identifican el hallazgo: Gitleaks imprime archivo, línea y regla (redactado);
Semgrep, archivo:línea e ID de regla; Grype y Trivy, paquete y CVE/GHSA; Checkov, ID del check y archivo:líneas;
ZAP, ID de la regla y URLs.

**Cómo pedir una excepción:** abrir un PR que edite el archivo de línea base correspondiente, con la
justificación y el destino en el propio archivo, y obtener la revisión del otro integrante. Un PR de
corrección nunca añade entradas: quita la suya (o pasa la regla de ZAP de WARN a FAIL). Única excepción
registrada: el PR de G4 cambia las 5 entradas de Trivy de `node:12-alpine` por 3 que trae la base más reciente
(`node:22-alpine`), todavía sin imagen corregida (ADR [`imagen-base-node22-alpine`](../docs/decisions/2026-12-02-imagen-base-node22-alpine.md)).

## Excepciones vigentes

Salen de la calibración del PR de G1 (líneas base calibradas con los mismos comandos e imágenes fijadas;
contrastadas una a una con los artefactos de los runs "antes", copiados en `security/reportes/antes/`).
Las de Trivy salen del reporte de la imagen construida en el PR de G4 (base `node:22-alpine`, Alpine 3.24.4),
no de G1: ver el ADR [`imagen-base-node22-alpine`](../docs/decisions/2026-12-02-imagen-base-node22-alpine.md).

Los destinos G10, G11 y G12 son grupos del plan que no se implementaron en esta entrega (ADR [`alcance-cinco-correcciones`](../docs/decisions/2026-12-02-alcance-cinco-correcciones.md)): esas entradas siguen abiertas y son los primeros próximos pasos.

| Herramienta | Entrada | Justificación | Destino |
|---|---|---|---|
| Grype | GHSA-xvch-5gv4-984h (minimist 0.0.10) | llega por `swig@1.4.2` → `optimist@0.6.1` (runtime). En swig solo `bin/swig.js:5` (el CLI) hace `require('optimist')`; `main` es `index` → `lib/swig`, y la app usa swig solo como motor de plantillas (`server.js:9`, `:116`, `:135`), así que el código vulnerable no se carga. ADR [`minimist-via-swig-excepcion`](../docs/decisions/2026-12-02-minimist-via-swig-excepcion.md) | excepción (swig); se revisa al migrar el motor de plantillas |
| Grype | GHSA-cf4h-3jhx-xvhq (underscore 1.9.1), GHSA-jqcg-44mw-7w3h (proxy-addr 2.0.4) | corrección dentro de semver | G12 |
| Grype | GHSA-v8w9-2789-6hhr (bson 1.0.9) | requiere salto mayor de `mongodb@2.2.36`; tiene alcance real (body parser JSON), no es candidato a VEX | excepción; G12 evalúa `overrides` de bson 1.1.x, si no, plan "migrar el driver" |
| VEX | GHSA-2rq5-699j-x7p6 / CVE-2023-25345 (swig 1.4.2, sin corrección) | `not_affected` / `vulnerable_code_cannot_be_controlled_by_adversary`: todos los `res.render()` usan nombres literales o de una lista fija y las plantillas son archivos del repo | excepción permanente mientras se use swig |
| Grant | `owasp-nodejs-goat` (la propia app) | `package.json` declara `"Apache 2.0"`, que no es un identificador SPDX | excepción; se corrige a `Apache-2.0` en la actualización de dependencias (G12), que toca `package.json` |
| Trivy | CVE-2026-107494 (libcrypto3, libssl3 3.5.9-r0; corregida en 3.5.10-r0) | DoS por cola ilimitada de tramas QUIC en OpenSSL. Node 22 no expone QUIC (`require('node:quic')` da `ERR_UNKNOWN_BUILTIN_MODULE`) y la app no usa QUIC ni HTTP/3; vale para la librería del sistema (solo la usan `apk-tools`, `libapk` y `ssl_client`) y para el OpenSSL 3.5.9 que lleva Node | actualización del digest de `node:22-alpine` (Dependabot, ecosistema docker en `/infra`): la base aún no publica una imagen con la corrección |
| Trivy | CVE-2026-124709 (libcrypto3, libssl3 3.5.9-r0; corregida en 3.5.9-r2) | DoS por fuga de memoria en servidores QUIC de OpenSSL; mismo alcance que CVE-2026-107494 (Node 22 no expone QUIC y la app no lo usa) | actualización del digest de `node:22-alpine` (Dependabot) |
| Trivy | CVE-2026-140044 (busybox, busybox-binsh, ssl_client 1.37.0-r31; corregida en 1.37.0-r32) | divulgación de información por el httpd de busybox que arranca `busybox-extras-openrc` sin document root: la imagen no tiene `busybox-extras` ni OpenRC ni `/etc/init.d`, y `busybox --list` no incluye `httpd` | actualización del digest de `node:22-alpine` (Dependabot) |
| ZAP | 10028 en WARN | open redirect en `/learn` | G11 |
| ZAP | 10038 en WARN | sin CSP: las vistas usan scripts inline | excepción (G8 la mantiene en WARN) |
| ZAP | 10055 en WARN | las respuestas 404 de Express traen `Content-Security-Policy: default-src 'self'` sin `frame-ancestors`, `form-action` ni `base-uri` | excepción; se resuelve con una CSP propia (mismo plan que 10038) |
| ZAP | 90022 en WARN | `/allocations/:id?threshold=<texto>` responde 500 con el error de la consulta `$where` (`allocations-dao.js:78`) | G10 |
| ZAP | 10019 en WARN | `/research` responde 200 sin `Content-Type` cuando falla la petición saliente (SSRF intencional, `research.js:15-27`) | pentest (G9) |
| ZAP | 10003 en WARN | jQuery 1.10.2 y Bootstrap 3.0.0 vendorizados en `app/assets/vendor/` (el SCA no los ve; Semgrep los excluye) | excepción; plan: pasarlos a dependencias npm |
| ZAP | 10017 en WARN | script de livereload de `config/env/development.js` (el compose no fija `NODE_ENV`) | excepción; plan: `NODE_ENV=production` |
| ZAP | 10109, 10111, 10112 en WARN | alertas informativas (aplicación moderna, identificación del login y de la cookie de sesión) | excepción (identificación, no vulnerabilidad) |
| ZAP | 10031 en WARN | posible XSS por atributo controlado en `/login` (Informational). Varía entre runs: dispara en la calibración local y en el run de `58ee92e` (https://github.com/Esaban17/NodeGoat/actions/runs/46949603610), pero dio PASS en el Run 3; su evidencia es `security/reportes/antes/zap-baseline-run4.json` | pentest (G9) |
| ZAP | 10049 en WARN | Content Cacheability (Informational): describe la cacheabilidad, no es una vulnerabilidad | excepción |
| ZAP | 10063 en WARN | falta `Permissions-Policy` | excepción; mismo plan que la CSP (10038) |
| ZAP | 10099 en WARN | Source Code Disclosure - SQL en `/tutorial` y `/tutorial/a1`: texto didáctico del tutorial (falso positivo) | excepción |
| ZAP | 10110 en WARN | Dangerous JS Functions en `/tutorial` y `/tutorial/a1`: el tutorial muestra `eval()` (falso positivo; el `eval` real lo corrige G5 y lo vigila el SAST) | excepción |
| ZAP | 90004 en WARN | faltan las cabeceras Cross-Origin-Embedder/Opener/Resource-Policy | excepción; mismo plan que la CSP (10038) |
| ZAP | 10027 en IGNORE | comentarios sospechosos en JS/HTML | ruido |
| ZAP | 10116 en IGNORE | ZAP is Out of Date: compara la versión fijada de ZAP con la última publicada; no dice nada de la app. **Preventiva**: en el run "antes" dio PASS, así que no está en `security/reportes/antes/` | excepción permanente (la versión sube con el digest) |

10049, 10063, 10099, 10110 y 90004 solo existen en el runner: `zap-baseline.py` actualiza sus complementos al arrancar (en local, sin esa actualización, no aparecen).

El spider del baseline (`zap-baseline.py`, sin credenciales) puede enviar el formulario de `/signup`, crear una cuenta propia y seguir con esa sesión (se comprobó en local: la colección `users` pasa de 3 a 4). Por eso 10019, 10028 y 90022 aparecen solo en algunos runs, y esas alertas corresponden a la sesión de un usuario cualquiera, no a la de `user1`. El escaneo autenticado (ZAP AF) excluye `/signup`, no envía formularios POST (`postForm: false`) y verifica que la sesión es la de `user1`.

Además, las vulnerabilidades intencionales de NodeGoat que no se corrigen (SSRF `research.js:15-16`, IDOR
`allocations.js:16-18`, XSS por `autoescape: false` `server.js:137`, contraseñas en claro `user-dao.js:25`,
CSRF desactivado `server.js:104-113`, `/benefits` sin `isAdmin` `index.js:55-56`) quedan en la línea base
de Semgrep vía `--baseline-commit` y son casos del plan de pentest.

## Runs "antes" (calibración del PR de G1)

- Run 1 — `secretos` y `sca` en rojo, sin línea base (`build`, `iac` y `dast` saltados):
  https://github.com/Esaban17/NodeGoat/actions/runs/46937316893
- Run 2 — `iac` en rojo (Checkov y Trivy), con la línea base de las etapas 1–3; `dast` no llegó a ejecutar
  ZAP porque el registro falló al servir su imagen (de ahí el paso de descarga con reintento):
  https://github.com/Esaban17/NodeGoat/actions/runs/46939779987
- Run 3 — `iac` y `dast` en rojo sin línea base de IaC, imagen ni DAST (15 reglas de ZAP en FAIL):
  https://github.com/Esaban17/NodeGoat/actions/runs/46942247872
- Runs en verde, con todas las excepciones de este documento: pestaña *Checks* del pull request
  https://github.com/Esaban17/NodeGoat/pull/1/checks

Copia de sus reportes en `security/reportes/antes/` (el de Gitleaks, redactado): `gitleaks.json`,
`semgrep.sarif`, `grype.json`, `grant.json` y `sbom.cdx.json` del Run 1; `checkov.json`, `trivy-image.json`,
`zap-baseline.{json,html}` y `zap-auth.{json,html}` del Run 3; `zap-baseline-run4.json` del primer run en
verde (evidencia de la regla 10031, que varía entre runs). En `semgrep.sarif` se redactó el fragmento con
el contenido de la llave privada de demo; el resto de los archivos son los artefactos tal como salieron.
SBOM versionado: `security/sbom/nodegoat.cdx.json`. Se regenera con el mismo comando e imagen fijada del paso
de Syft del job `sca` cada vez que cambian las dependencias; ahora refleja el árbol sin `forever` (108 entradas
eliminadas del lockfile y 230 que quedan solo como dependencias de desarrollo, fuera del SBOM de runtime).

## Evidencia de que los gates bloquean

Dos pull requests que **no se mergean** introducen hallazgos a propósito sobre `main` y quedan en rojo:

- [PR #7](https://github.com/Esaban17/NodeGoat/pull/7): `eval(req.query.x)`, una llave RSA desechable y `lodash@4.17.4` → `secretos`, `sast` y `sca` en rojo ([run 46957303897](https://github.com/Esaban17/NodeGoat/actions/runs/46957303897)); `build`, `iac` y `dast` no llegan a ejecutarse.
- [PR #9](https://github.com/Esaban17/NodeGoat/pull/9): `USER root` en la imagen → `sast` en rojo ([run 46970278894](https://github.com/Esaban17/NodeGoat/actions/runs/46970278894)); y sin `app.disable("x-powered-by")` → solo `dast` en rojo, por la regla 10037 ([run 46972325261](https://github.com/Esaban17/NodeGoat/actions/runs/46972325261)).

## Limitaciones conocidas

- **Gitleaks en modo `dir`** escanea el árbol del PR, no el historial: no ve un secreto que se agregó y se
  borró dentro del mismo PR, ni la llave de 2016 que seguirá en el historial después de G6 (la historia no
  se reescribe). Se compensa con el secret scanning y la push protection de GitHub (pendiente manual P5).
- **Secretos retirados en G6 (riesgo aceptado del historial):** G6 borró `artifacts/cert/` (llave privada RSA
  y certificado) y sacó del código `zapApiKey`, `cookieSecret` y `cryptoKey`: ahora vienen de `ZAP_API_KEY`,
  `COOKIE_SECRET` y `CRYPTO_KEY` (si faltan, `zapApiKey` queda vacía y los otros dos son aleatorios por
  proceso; ningún valor fijo queda en la configuración) y `.gitleaksignore` quedó sin entradas. El tutorial
  sigue mostrando valores de ejemplo como texto (p. ej. un `cryptoKey` en `app/views/tutorial/a6.html:83`):
  no son configuración y nada los usa. Los valores viejos siguen en el historial de git. Se acepta porque la
  llave es de un certificado autofirmado de demo, vencido el 2016-04-24 y sin uso (`server.js:18-28`
  comentado), y los otros valores eran de ejemplo, públicos en el NodeGoat original, y no protegen nada
  desplegado. La historia no se reescribe (ADR `gates-trinquete-con-linea-base`); un despliegue real define
  sus propios `COOKIE_SECRET` y `CRYPTO_KEY`.
- **Allowlist de rutas** de Gitleaks: solo `security/reportes/` y `security/sbom/`, porque son salidas de
  escáneres (redactadas: Gitleaks y Trivy ocultan el valor, y el fragmento de la llave de demo se redactó en
  la copia del SARIF) que se reescriben en varios grupos; un fingerprint por línea no
  sería estable. Los archivos que esos reportes citan se escanean en su ubicación original.
- **Semgrep `--baseline-commit`** solo analiza los archivos cambiados respecto de la base del PR.

## Credenciales del escaneo autenticado

`.zap/plan.yaml` usa `user1` / `User1_123`: la cuenta semilla **pública** de la app de entrenamiento
(`artifacts/db-reset.js` y README de NodeGoat). No es un secreto y solo existe en el contenedor efímero del
runner o en la instancia local. ZAP solo apunta a `http://localhost:4000` (el contenedor propio).

## KEV y EPSS

Solo avisan: no forman parte de ningún gate. Grype incluye EPSS en `grype.json`; la pertenencia al catálogo
KEV de CISA y el EPSS se revisan a mano en la tabla de priorización de `resultados.md`.
