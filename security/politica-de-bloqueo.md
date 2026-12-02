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
| SCA licencias (`sca`, Grant) | licencia detectada fuera de la lista permitida (MIT, ISC, Apache-2.0, BSD-2/3-Clause, 0BSD, CC0-1.0, Unlicense): GPL, LGPL, AGPL, SSPL y cualquier otra no revisada | paquetes sin licencia declarada en el lockfile (no bloquean; limitación del SBOM) | `ignore-packages` de `.grant.yaml` | PR que añade el paquete con justificación |
| IaC (`iac`, Checkov) | check fallido sobre `infra/` (Dockerfile, Ansible) que no esté en `soft-fail-on` | checks en `soft-fail-on` (buenas prácticas menores) | `skip-check` de `.checkov.yaml` (deuda con plan y grupo) | PR que añade el ID con comentario; `skip-check` solo para deuda con destino |
| Imagen (`iac`, Trivy) | HIGH o CRITICAL **con corrección** en paquetes del SO de la imagen construida | librerías npm y secretos de la imagen (en `trivy-image.json`; las librerías las bloquea Grype y los secretos Gitleaks) | `.trivyignore.yaml` (`id` + `statement`) y el mismo VEX | PR que añade la entrada con `statement` |
| DAST (`dast`, ZAP baseline) | prueba de humo de login rota; alerta cuya regla está en FAIL en `.zap/rules.tsv`; escaneo autenticado que no llega a `/profile` | reglas en WARN (`-I`); el ZAP AF autenticado es informativo | `.zap/rules.tsv` (WARN/IGNORE con comentario) | PR que pasa una regla a WARN con justificación; las correcciones la devuelven a FAIL |

Los mensajes de cada gate identifican el hallazgo: Gitleaks imprime archivo, línea y regla (redactado);
Semgrep, archivo:línea e ID de regla; Grype y Trivy, paquete y CVE/GHSA; Checkov, ID del check y archivo:líneas;
ZAP, ID de la regla y URLs.

**Cómo pedir una excepción:** abrir un PR que edite el archivo de línea base correspondiente, con la
justificación y el destino en el propio archivo, y obtener la revisión del otro integrante. Un PR de
corrección nunca añade entradas: quita la suya (o pasa la regla de ZAP de WARN a FAIL).

## Excepciones vigentes

Salen de la calibración del PR de G1 (líneas base calibradas con los mismos comandos e imágenes fijadas;
se contrastan con los artefactos de los runs "antes", PENDIENTE-RUN).

| Herramienta | Entrada | Justificación | Destino |
|---|---|---|---|
| Grype | GHSA-xvch-5gv4-984h (minimist 0.0.8, 1.2.0, 1.2.5, 0.0.10), GHSA-fhjf-83wg-r2j9 (mixin-deep 1.3.1), GHSA-4g88-fppr-53pp (set-value 0.4.3, 2.0.0), GHSA-8r6j-v8pm-fqw3 y GHSA-xv2f-5jw4-v95m (fsevents 1.2.9), GHSA-23hp-3jrh-7fpw (tar 4.4.8) | cadena transitiva de `forever`, que no usa el código (solo el `Procfile`); minimist 0.0.10 llega también por swig | G7 |
| Grype | GHSA-cf4h-3jhx-xvhq (underscore 1.9.1), GHSA-jqcg-44mw-7w3h (proxy-addr 2.0.4) | corrección dentro de semver | G12 |
| Grype | GHSA-v8w9-2789-6hhr (bson 1.0.9) | requiere salto mayor de `mongodb@2.2.36`; tiene alcance real (body parser JSON), no es candidato a VEX | excepción; G12 evalúa `overrides` de bson 1.1.x, si no, plan "migrar el driver" |
| VEX | GHSA-2rq5-699j-x7p6 / CVE-2023-25345 (swig 1.4.2, sin corrección) | `not_affected` / `vulnerable_code_cannot_be_controlled_by_adversary`: todos los `res.render()` usan nombres literales o de una lista fija y las plantillas son archivos del repo | excepción permanente mientras se use swig |
| Grant | `owasp-nodejs-goat` (la propia app) | `package.json` declara `"Apache 2.0"`, que no es un identificador SPDX | excepción; se corrige a `Apache-2.0` en un PR que toque `package.json` |
| Checkov | CKV_DOCKER_2 | `infra/Dockerfile` sin HEALTHCHECK | G4 |
| Trivy | CVE-2022-37434 (zlib), CVE-2022-4450, CVE-2023-0215, CVE-2023-0286, CVE-2023-0464 (libcrypto1.1/libssl1.1) | base `node:12-alpine` (Alpine 3.15, EOL) | G4 |
| ZAP | 10020, 10021, 10037, 10054 en WARN | cabeceras y cookie SameSite ausentes | G8 |
| ZAP | 10028 en WARN | open redirect en `/learn` | G11 |
| ZAP | 10038 en WARN | sin CSP: las vistas usan scripts inline | excepción (G8 la mantiene en WARN) |
| ZAP | 10055 en WARN | las respuestas 404 de Express traen `Content-Security-Policy: default-src 'self'` sin `frame-ancestors`, `form-action` ni `base-uri` | excepción; se resuelve con una CSP propia (mismo plan que 10038) |
| ZAP | 90022 en WARN | `/allocations/:id?threshold=<texto>` responde 500 con el error de la consulta `$where` (`allocations-dao.js:78`) | G10 |
| ZAP | 10019 en WARN | `/research` responde 200 sin `Content-Type` cuando falla la petición saliente (SSRF intencional, `research.js:15-27`) | pentest (G9) |
| ZAP | 10003 en WARN | jQuery 1.10.2 y Bootstrap 3.0.0 vendorizados en `app/assets/vendor/` (el SCA no los ve; Semgrep los excluye) | excepción; plan: pasarlos a dependencias npm |
| ZAP | 10017 en WARN | script de livereload de `config/env/development.js` (el compose no fija `NODE_ENV`) | excepción; plan: `NODE_ENV=production` |
| ZAP | 10031, 10109, 10111, 10112 en WARN; 10027 en IGNORE | alertas informativas (identificación de login/sesión, posible XSS a verificar en el pentest, comentarios) | pentest (G9) / ruido |

El spider del baseline (sin credenciales) a veces entra con la sesión que crea al enviar `/signup`; por eso 10028, 90022 y 10019 aparecen solo en algunos runs.

Además, las vulnerabilidades intencionales de NodeGoat que no se corrigen (SSRF `research.js:15-16`, IDOR
`allocations.js:16-18`, XSS por `autoescape: false` `server.js:137`, contraseñas en claro `user-dao.js:25`,
CSRF desactivado `server.js:104-113`, `/benefits` sin `isAdmin` `index.js:55-56`) quedan en la línea base
de Semgrep vía `--baseline-commit` y son casos del plan de pentest.

## Runs "antes" (calibración del PR de G1)

- Run 1 (etapas 1–3 en rojo, sin línea base; `build`, `iac` y `dast` saltados): PENDIENTE-RUN
- Run 2 (etapas 5–6 en rojo, sin línea base de IaC, imagen y DAST): PENDIENTE-RUN
- Run 3 (en verde): PENDIENTE-RUN

Copia de sus reportes: `security/reportes/antes/` (PENDIENTE-RUN; los de Gitleaks, redactados).
SBOM versionado: `security/sbom/nodegoat.cdx.json` (PENDIENTE-RUN: copia del `sbom.cdx.json` del run en verde).

## Limitaciones conocidas

- **Gitleaks en modo `dir`** escanea el árbol del PR, no el historial: no ve un secreto que se agregó y se
  borró dentro del mismo PR, ni la llave de 2016 que seguirá en el historial después de G6 (la historia no
  se reescribe). Se compensa con el secret scanning y la push protection de GitHub (pendiente manual P5).
- **Secretos retirados en G6 (riesgo aceptado del historial):** G6 borró `artifacts/cert/` (llave privada RSA
  y certificado) y sacó del código `zapApiKey`, `cookieSecret` y `cryptoKey`: ahora vienen de `ZAP_API_KEY`,
  `COOKIE_SECRET` y `CRYPTO_KEY` (si faltan, `zapApiKey` queda vacía y los otros dos son aleatorios por
  proceso; ningún valor fijo queda en el repo) y `.gitleaksignore` quedó sin entradas. Los valores viejos
  siguen en el historial de git. Se acepta porque la llave es de un certificado autofirmado de demo, vencido
  el 2016-04-24 y sin uso (`server.js:18-28` comentado), y los otros valores eran de ejemplo, públicos en el
  NodeGoat original, y no protegen nada desplegado. La historia no se reescribe (ADR
  `gates-trinquete-con-linea-base`); un despliegue real define sus propios `COOKIE_SECRET` y `CRYPTO_KEY`.
- **Allowlist de rutas** de Gitleaks: solo `security/reportes/` y `security/sbom/`, porque son salidas de
  escáneres (ya redactadas o sin secretos) que se reescriben en varios grupos; un fingerprint por línea no
  sería estable. Los archivos que esos reportes citan se escanean en su ubicación original.
- **Semgrep `--baseline-commit`** solo analiza los archivos cambiados respecto de la base del PR.

## Credenciales del escaneo autenticado

`.zap/plan.yaml` usa `user1` / `User1_123`: la cuenta semilla **pública** de la app de entrenamiento
(`artifacts/db-reset.js` y README de NodeGoat). No es un secreto y solo existe en el contenedor efímero del
runner o en la instancia local. ZAP solo apunta a `http://localhost:4000` (el contenedor propio).

## KEV y EPSS

Solo avisan: no forman parte de ningún gate. Grype incluye EPSS en `grype.json`; la pertenencia al catálogo
KEV de CISA y el EPSS se revisan a mano en la tabla de priorización de `resultados.md`.
