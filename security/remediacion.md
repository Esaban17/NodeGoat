# Remediación: hallazgos corregidos y excepciones

Fase 7 pide corregir al menos 5 hallazgos con pull requests que muestren el antes y el después. Se corrigieron 5 (H1 a H5), uno por PR y de cuatro herramientas distintas; H6, H7 y H8 quedaron sin corregir y siguen como excepciones documentadas.

**Cómo leer las cifras.**

- **Antes.** Los runs de calibración del PR #1 sobre el código original, sin línea base:
  - [Run 1 `46937316893`](https://github.com/Esaban17/NodeGoat/actions/runs/46937316893) (SHA `0666402`): `secretos` y `sca` en rojo.
  - [Run 3 `46942247872`](https://github.com/Esaban17/NodeGoat/actions/runs/46942247872) (SHA `19023e5`): `iac` y `dast` en rojo.
  - Sus reportes están en `security/reportes/antes/`.
- **Después.** El último run en verde de cada PR de corrección. El reporte de la herramienta correspondiente está en `security/reportes/despues/`, con el número del PR como prefijo.
- **Alcance de cada run.** Cada run mide solo su PR sobre el `main` de ese momento, así que las cifras de distintos PR no se suman.
- **Fecha.** Todo el estado es del 2026-12-02.

## Hallazgos corregidos

| # | Hallazgo (herramienta) | PR y estado | Antes | Después | Cambio de línea base |
|---|---|---|---|---|---|
| H1 | Dockerfile sin `HEALTHCHECK`, base `node:12-alpine` sin soporte y sin digest, npm en runtime (`infra/Dockerfile`) · Checkov + Trivy | [#2](https://github.com/Esaban17/NodeGoat/pull/2), mergeado | Run 3. Checkov: 57 aprobados, **1 fallido** (`CKV_DOCKER_2`). Trivy, SO, HIGH/CRITICAL con corrección: **9** (1 C, 8 H; 5 CVE). Trivy, paquetes Node: 134 (14 C, 76 H) | [Run `46955926676`](https://github.com/Esaban17/NodeGoat/actions/runs/46955926676) (`aba6005`). Checkov: 43 aprobados, 0 fallidos. Trivy SO: 7 H (3 CVE, sin imagen corregida publicada). Paquetes Node: 76 (9 C, 39 H) · `pr2-checkov.json`, `pr2-trivy-image.json` | `.checkov.yaml`: sale `CKV_DOCKER_2` y queda vacío. `.trivyignore.yaml`: salen 5 CVE de `node:12-alpine` y entran 3 de `node:22-alpine` (ver excepciones) |
| H2 | SSJS injection: `eval()` sobre `req.body` (`app/routes/contributions.js:32-34`) · Semgrep | [#3](https://github.com/Esaban17/NodeGoat/pull/3), mergeado | Run 1. Semgrep: 36 hallazgos (13 ERROR), **9** en `contributions.js:32-34` (`nodegoat-eval-request` y `code-string-concat` en ERROR, `eval-detected` en WARNING) | [Run `46955945143`](https://github.com/Esaban17/NodeGoat/actions/runs/46955945143) (`b148682`). 27 (7 ERROR), 0 en `contributions.js`; nuevo gate de propiedades (fast-check) sobre `toPercent()` · `pr3-semgrep.sarif` | Ninguna: el gate SAST compara contra el commit base (`--baseline-commit`) y no tiene lista de excepciones |
| H3 | Secretos en el repo: llave RSA `artifacts/cert/server.key:1`; `zapApiKey` en `config/env/development.js:6` y `test.js:6`; `cookieSecret` y `cryptoKey` fijos · Gitleaks | [#4](https://github.com/Esaban17/NodeGoat/pull/4), mergeado | Run 1. Gitleaks: **3** (1 `private-key`, 2 `generic-api-key`), job en rojo. Trivy (Run 3): 1 secreto en la imagen | [Run `46955963981`](https://github.com/Esaban17/NodeGoat/actions/runs/46955963981) (`475f7b3`). Gitleaks: 0, con `.gitleaksignore` vacío. Trivy: 0 secretos · `pr4-gitleaks.json` | `.gitleaksignore`: salen las 3 huellas y queda sin entradas |
| H4 | `forever` declarada en producción y sin uso: trae la mayor parte de las críticas · Grype | [#5](https://github.com/Esaban17/NodeGoat/pull/5), mergeado | Run 1. SBOM: 418 componentes. Grype, sin línea base: **14 C**, 58 H, 23 M, 10 L (105) | [Run `46957919062`](https://github.com/Esaban17/NodeGoat/actions/runs/46957919062) (`32df237`). SBOM: 129. Grype: 4 C, 14 H, 10 M, 7 L (35). Las 4 C están en la línea base · `pr5-grype.json`, `pr5-sbom.cdx.json` | `.grype.yaml`: salen 9 entradas (minimist 0.0.8, 1.2.0 y 1.2.5; mixin-deep; set-value 0.4.3 y 2.0.0; fsevents ×2; tar) y quedan 4 |
| H5 | Sin `X-Frame-Options` ni `X-Content-Type-Options`, `X-Powered-By` expuesto, cookie sin `SameSite` (`server.js`) · ZAP | [#6](https://github.com/Esaban17/NodeGoat/pull/6), mergeado | Run 3. ZAP baseline: 10020, 10021, 10037 y 10054, con **5 instancias cada una** | [Run `46957926170`](https://github.com/Esaban17/NodeGoat/actions/runs/46957926170) (`be98a47`). Las 4 reglas: 0 instancias · `pr6-zap-baseline.json`/`.html` | `.zap/rules.tsv`: las 4 reglas pasan de WARN a FAIL. Quedan 48 FAIL, 16 WARN y 2 IGNORE |

**Notas sobre las cifras.**

- **H1, Trivy.** Las 3 CVE nuevas son de OpenSSL (pila QUIC) y busybox. La base más reciente aún no publica una imagen con la corrección. Paquetes Node baja de 134 a 76 porque los 58 hallazgos del npm global de la imagen desaparecen al quitarlo; los 76 de la app no cambian.
- **H4, Grype.** De los 105 hallazgos se cuenta sin línea base y con el VEX, en los dos runs. El paquete swig (1 H) queda fuera de ambos conteos por el VEX.
- **H4, "corregidas".** Las 43 críticas y altas que desaparecen **salen del SBOM de runtime**. Casi todas siguen en el lockfile como dependencias de desarrollo; nconf, i y minimist 1.2.5 desaparecen del todo. El detalle está en `security/reportes/despues/priorizacion-sca.csv`.
- **H5, alertas totales.** El total de alertas del baseline varía entre runs: 10019, 10028 y 90022 solo aparecen cuando el spider se registra. Por eso la comparación se hace por ID de regla.
- **PR #6, run.** El primer intento del run `46957926170` falló en `sca` por un error de red al descargar la base de Grype ("connection reset by peer"), no por un hallazgo; el reintento pasó en verde.

**Los gates bloquean de verdad.**

- El [PR #7](https://github.com/Esaban17/NodeGoat/pull/7) (evidencia, no se mergea) introduce tres cosas a propósito:
  - un `eval(req.query.x)`;
  - una llave RSA desechable;
  - `lodash@4.17.4`.
- En su [run `46957303897`](https://github.com/Esaban17/NodeGoat/actions/runs/46957303897), `secretos`, `sast` y `sca` quedan en rojo, y `build`, `iac` y `dast` se saltan.
- El [PR #9](https://github.com/Esaban17/NodeGoat/pull/9) (evidencia, no se mergea) deshace dos correcciones:
  - con `USER root` al final de `infra/Dockerfile`, el [run `46970278894`](https://github.com/Esaban17/NodeGoat/actions/runs/46970278894) quedó en rojo ya en `sast` (Semgrep `dockerfile.security.last-user-is-root`), antes de construir la imagen; Checkov también lo marca en local (`CKV_DOCKER_8`);
  - sin `app.disable("x-powered-by")`, el [run `46972325261`](https://github.com/Esaban17/NodeGoat/actions/runs/46972325261) queda en rojo solo en `dast` (ZAP: `FAIL-NEW` 10037 con 5 instancias; esa regla pasó a FAIL con el PR #6) y las demás etapas en verde.

## Hallazgos no corregidos (margen del proyecto)

Estaban planificados como margen por encima de los 5 exigidos. Por tiempo no se implementaron y siguen como excepciones vigentes.

| # | Hallazgo | Detector y estado actual | Por qué sigue | Plan |
|---|---|---|---|---|
| H6 | NoSQL/SSJS injection con `$where` e interpolación de `threshold` (`app/data/allocations-dao.js:78`) | Semgrep `nodegoat-mongo-where-interpolation` (ERROR), que sigue en `pr3-semgrep.sarif`. ZAP 90022 en WARN (`/allocations/:id?threshold=ZAP` → 500) | Línea base de Semgrep (`--baseline-commit`) y regla en WARN | `toThreshold()` + `$gt`; caso del plan de pentest |
| H7 | Open redirect en `/learn?url=` (`app/routes/index.js:72`) | Semgrep `express-open-redirect` y `nodegoat-open-redirect-request`. ZAP 10028 (High) en WARN | Igual que H6 | `safeRedirect()` con lista permitida |
| H8 | Dependencias de runtime desactualizadas: `marked@0.3.5` (XSS/ReDoS), `qs`, `body-parser`, `underscore`, `proxy-addr` | Grype; las HIGH no bloquean, y `underscore` y `proxy-addr` están en `.grype.yaml` | Corrección dentro de semver pendiente | `npm audit fix --omit=dev` sin `--force` (priorización en `resultados.md`) |

## Excepciones vigentes

Coinciden con las líneas base del árbol integrado. Cada una lleva su justificación dentro del propio archivo; el detalle está en `security/politica-de-bloqueo.md`.

| Herramienta y archivo | Entradas | Resumen |
|---|---|---|
| Gitleaks `.gitleaksignore` | 0 | Sin excepciones. Riesgo aceptado: la llave de demo (vencida en 2016) sigue en el historial de git, que no se reescribe |
| Checkov `.checkov.yaml` | 0 | `skip-check` y `soft-fail-on` vacíos |
| Grype `.grype.yaml` | 4 | minimist 0.0.10 (solo la carga el CLI de swig; ADR `minimist-via-swig-excepcion`); underscore 1.9.1 y proxy-addr 2.0.4 (corrección en semver, H8); bson 1.0.9 (exige migrar el driver `mongodb@2`; tiene alcance real, no es candidato a VEX) |
| **VEX** `security/vex/nodegoat.openvex.json` | 1 | swig 1.4.2, GHSA-2rq5-699j-x7p6 / CVE-2023-25345, sin versión corregida: `not_affected`, justificación `vulnerable_code_cannot_be_controlled_by_adversary`. Todos los `res.render()` usan nombres de plantilla fijos (24 llamadas en `app/routes`) y las plantillas son archivos del repo |
| Trivy `.trivyignore.yaml` | 3 | CVE-2026-107494 y CVE-2026-124709 (OpenSSL QUIC: Node 22 no expone QUIC); CVE-2026-140044 (httpd de busybox: no está en la imagen). Salen al actualizar el digest de `node:22-alpine` |
| Grant `.grant.yaml` | 1 | La propia app (`owasp-nodejs-goat`): declara `"Apache 2.0"`, que no es un identificador SPDX |
| ZAP `.zap/rules.tsv` | 16 WARN, 2 IGNORE | WARN: 10003, 10017, 10019, 10028, 10031, 10038, 10049, 10055, 10063, 10099, 10109, 10110, 10111, 10112, 90004 y 90022. IGNORE: 10027 y 10116. Cada regla lleva su motivo en la política |
| Semgrep (`--baseline-commit`) | — | Vulnerabilidades intencionales de NodeGoat que son casos del plan de pentest: SSRF (`research.js:15-16`), IDOR (`allocations.js:16-18`), XSS por `autoescape: false`, contraseñas en claro, CSRF desactivado y `/benefits` sin `isAdmin` |
