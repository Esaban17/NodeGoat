# Resultados por herramienta y priorización

Este documento resume qué encontró cada herramienta del pipeline antes y después de las correcciones.

**De dónde salen los números.**

- **Antes.** El código original, en los runs de calibración del PR #1, sin línea base:
  - [Run 1 `46937316893`](https://github.com/Esaban17/NodeGoat/actions/runs/46937316893) (SHA `0666402`), para secretos, SAST y SCA;
  - [Run 3 `46942247872`](https://github.com/Esaban17/NodeGoat/actions/runs/46942247872) (SHA `19023e5`), para IaC y DAST.

  Sus reportes están en `security/reportes/antes/`.
- **Después.** El último run en verde del PR que corrige cada hallazgo (ADR `despues-por-pr-de-correccion`). El reporte está en `security/reportes/despues/`, con el número del PR como prefijo.
- **Versiones.** Las herramientas son las de la imagen fijada del workflow: Gitleaks 8.30.1, Semgrep 1.187.0, Syft 1.57.2, Grype 0.122.1 (misma base de datos v6.1.10 del 2026-12-02 en ambos runs), Checkov 3.4.14, Trivy 0.77.0 y ZAP 2.17.1.

## Conteos antes y después

| Herramienta (etapa) | Antes | Después | Run "después" (SHA) · reporte |
|---|---|---|---|
| Gitleaks (secretos) | 3 hallazgos: 1 `private-key`, 2 `generic-api-key` | 0, sin excepciones | PR #4 · [`46955963981`](https://github.com/Esaban17/NodeGoat/actions/runs/46955963981) (`475f7b3`) · `pr4-gitleaks.json` |
| Semgrep (SAST), total / ERROR | 36 / 13 | 27 / 7 | PR #3 · [`46955945143`](https://github.com/Esaban17/NodeGoat/actions/runs/46955945143) (`b148682`) · `pr3-semgrep.sarif` |
| Syft (SBOM), componentes | 418 | 129 | PR #5 · [`46957919062`](https://github.com/Esaban17/NodeGoat/actions/runs/46957919062) (`32df237`) · `pr5-sbom.cdx.json` |
| Grype (SCA), C / H / M / L | 14 / 58 / 23 / 10 (105) | 4 / 14 / 10 / 7 (35) | mismo run · `pr5-grype.json` |
| Grant (licencias) | 1 paquete rechazado (la propia app) de 384; 317 sin licencia declarada | 0 rechazados (1 exceptuado) de 127; 126 sin licencia declarada | mismo run (artefacto `reportes-sca`) |
| Checkov (IaC), aprobados / fallidos | 57 / 1 (`CKV_DOCKER_2`) | 43 / 0 | PR #2 · [`46955926676`](https://github.com/Esaban17/NodeGoat/actions/runs/46955926676) (`aba6005`) · `pr2-checkov.json` |
| Trivy, SO de la imagen, HIGH/CRITICAL con corrección | 9 (1 C, 8 H; Alpine 3.15.4, sin soporte) | 7 H (3 CVE en `.trivyignore.yaml`; Alpine 3.24.4) | mismo run · `pr2-trivy-image.json` |
| Trivy, paquetes Node de la imagen | 134 (14 C, 76 H) | 76 (9 C, 39 H) | mismo run |
| ZAP baseline, reglas 10020, 10021, 10037 y 10054 | 5 instancias cada una | 0 | PR #6 · [`46957926170`](https://github.com/Esaban17/NodeGoat/actions/runs/46957926170) (`be98a47`) · `pr6-zap-baseline.json` |
| ZAP AF autenticado (`user1`), alertas | 14 | 10 | mismo run (artefacto `reportes-dast`) |
| ZAP escaneo activo local | — | 14 alertas: 4 altas, 3 medias, 2 bajas y 5 informativas | local, árbol integrado · `zap-full.html`/`.json` |

**Cómo leer estos conteos.**

- **Grype.** Los conteos son sin línea base y con el VEX. En el run después, las 4 críticas son las 4 entradas de `.grype.yaml`.
- **Semgrep.** Los otros PR también cambian el total: PR #4 lo baja a 35 (sale `detected-private-key`), PR #6 sobre la base anterior a 35 (sale `express-cookie-session-no-httponly`; run [`46956478377`](https://github.com/Esaban17/NodeGoat/actions/runs/46956478377)) y PR #2 lo sube a 37 (una regla nueva, `dependabot-missing-cooldown`, en `.github/dependabot.yml:21`). Las cifras de distintos PR no se suman.
- **ZAP baseline.** El total de alertas varía entre runs (10019, 10028 y 90022 solo aparecen cuando el spider se registra), por eso se compara por ID de regla.
- **ZAP en local.** En local ZAP no actualiza sus complementos y reporta menos reglas pasivas que en el runner: faltan 10049, 10063, 10099, 10110 y 90004.

## SAST: los 5 hallazgos más relevantes (Semgrep, `security/reportes/antes/semgrep.sarif`)

Las referencias `archivo:línea` son del código original que escaneó ese run (SHA `0666402`), no del árbol actual.

| # | Regla (severidad) | Archivo:línea | ¿Verdadero? | Causa | Estado |
|---|---|---|---|---|---|
| 1 | `nodegoat-eval-request` y `code-string-concat` (ERROR), `eval-detected` (WARNING) | `app/routes/contributions.js:32-34` | Verdadero | `eval(req.body.preTax)` y los otros dos campos: ejecución de JavaScript en el servidor (`process.exit(1)` tumbaba la app) | Corregido, PR #3 |
| 2 | `nodegoat-mongo-where-interpolation` (ERROR) | `app/data/allocations-dao.js:78` | Verdadero | `threshold` del query string se interpola dentro de un `$where` de MongoDB | Sin corregir (H6); el escaneo activo solo vio el error 500 (regla 90022) |
| 3 | `nodegoat-ssrf-request-url` (ERROR) | `app/routes/research.js:16` | Verdadero | `needle.get(req.query.url + req.query.symbol)`: el servidor pide cualquier URL que mande el usuario | Intencional; caso del plan de pentest |
| 4 | `express-open-redirect` (WARNING) y `nodegoat-open-redirect-request` (ERROR) | `app/routes/index.js:72` | Verdadero | `res.redirect(req.query.url)` sin lista permitida | Sin corregir (H7) |
| 5 | `detected-private-key` (ERROR) | `artifacts/cert/server.key:1` | Verdadero | Llave RSA de un certificado de demo versionada en el repo | Corregido, PR #4 |

**Falsos positivos y casos dudosos.**

- **`detected-bcrypt-hash` (ERROR), falso positivo.** Aparece en `artifacts/db-reset.js:19, 28 y 36`. Son hashes dentro de comentarios, de las contraseñas semilla públicas, y la app no los usa.
- **`django-no-csrf-token`, verdadero por coincidencia.** Aparece en `app/views/login.html:107` y en otras dos vistas. Es una regla para plantillas de Django y las vistas son de Swig, pero el problema existe: CSRF está desactivado en `server.js`.

## SCA: priorización (CVSS, EPSS, KEV y alcanzabilidad)

**Alcance.** La tabla cubre todas las CRITICAL y HIGH de runtime del run "antes": 62 pares aviso + paquete@versión. Son 72 coincidencias de Grype, más swig, que entra por el VEX; Grype repite algunos pares porque la misma versión aparece en varias rutas del lockfile. De esos 62 pares, 19 siguen vivos y 43 salieron del SBOM de runtime con el PR #5.

**Fuentes y fecha.**

- **CVSS v3.** Es el del aviso GHSA que usa Grype; el asterisco (\*) marca el de NVD cuando el aviso no lo trae.
- **EPSS.** Consultado en `https://api.first.org/data/v1/epss?cve=…` el 2026-12-02 a las 19:55 UTC. La respuesta está en `security/reportes/despues/epss-consulta.json`.
- **KEV.** Se revisó el catálogo JSON oficial de CISA (versión 2026.11.30, 1810 entradas) en la misma fecha: **ninguno** de los 53 CVE está en KEV. El cruce está en `security/reportes/despues/kev-consulta.json`.
- **Detalle.** El listado completo, fila por fila, está en `security/reportes/despues/priorizacion-sca.csv`.

**Vivas** (de mayor a menor prioridad):

| Paquete | Aviso / CVE | Sev. | CVSS | EPSS (percentil) | ¿Alcanzable? | Decisión |
|---|---|---|---|---|---|---|
| qs 6.5.2 | GHSA-hrpp-h998-j3pp / CVE-2022-24999 | H | 7.5 | 0.200 (p97) | **Sí**: Express 4.16.4 parsea con qs el query string de cualquier URL, sin sesión | Prioridad 1; corrección dentro de semver (express ≥ 4.17.3), pendiente (H8) |
| marked 0.3.5 | GHSA-rrrm-qjm4-v8hf / CVE-2022-21680; GHSA-5v2h-r2cx-5xgj / CVE-2022-21681; GHSA-x5pg-88wf-qq4p / CVE-2017-16114 | H ×3 | 7.5 | 0.030 / 0.029 / 0.017 | **Sí**: los memos del usuario se renderizan con marked (`server.js:139`, `memos.html`) | Prioridad 2; 0.3.9 está en la misma rama, 4.0.10 es salto mayor (H8) |
| body-parser 1.18.3 | GHSA-qwcr-r2fm-qrc7 / CVE-2024-45590; GHSA-27r3-jxmh-p828 / CVE-2026-111181 | H ×2 | 7.5 | 0.010 / 0.005 | **Sí**: `json()` y `urlencoded()` para todas las rutas (`server.js:82-85`) | Prioridad 2; corrección dentro de semver (H8) |
| bson 1.0.9 | GHSA-v8w9-2789-6hhr / CVE-2020-7610 | C | 9.8 | 0.023 (p84) | **Sí**: lo usa el driver en cada consulta y hay body parser JSON | Excepción en `.grype.yaml`: exige migrar `mongodb@2` |
| underscore 1.9.1 | GHSA-cf4h-3jhx-xvhq / CVE-2021-23358 (C); GHSA-qpx9-hpmf-5gmw / CVE-2026-27601 (H) | C, H | 9.8; 5.9 | 0.042 / 0.010 | No: `config/config.js:1` lo importa pero no llama a ninguna función | Excepción en `.grype.yaml`; quitar el import |
| minimist 0.0.10 | GHSA-xvch-5gv4-984h / CVE-2021-44906 | C | 9.8 | 0.046 (p92) | No: solo la carga el CLI de swig (`bin/swig.js:5`) | Excepción (ADR `minimist-via-swig-excepcion`) |
| proxy-addr 2.0.4 | GHSA-jqcg-44mw-7w3h / CVE-2026-90711 | C | 9.1 | 0.003 | No: solo afecta con `trust proxy`, que la app no configura | Excepción en `.grype.yaml` (H8) |
| swig 1.4.2 | GHSA-2rq5-699j-x7p6 / CVE-2023-25345 | H | 7.5 | 0.011 | No: plantillas con nombres fijos | **VEX** `not_affected` (ver abajo) |
| uglify-js 2.4.24 | GHSA-c9f4-xj24-8jqx / CVE-2015-8858 | H | 7.5 | 0.024 | No: solo la carga el CLI de swig (`bin/swig.js:10`) | Aceptada: HIGH no bloquea |
| path-to-regexp 0.1.7 | GHSA-9wv6-86v2-598j, GHSA-rhx6-c78j-4q9w, GHSA-37ch-88jc-xwx2 (CVE-2024-45296, CVE-2024-52798, CVE-2026-4867) | H ×3 | 7.5 | 0.009 / 0.008 / 0.008 | No: hace falta tener 2 o más parámetros en un mismo segmento, y cada ruta de la app tiene uno | Aceptada; sale al actualizar express |
| semver 5.6.0 | GHSA-c2qf-rxjj-qqgw / CVE-2022-25883 | H | 7.5 | 0.028 | No: `require_optional` compara versiones de módulos, no datos del request | Aceptada |
| debug 2.2.0 | GHSA-9vvw-cc9w-f27h / CVE-2017-20165 | H | 7.5 | 0.022 | No: llega por helmet 2.3.0, que no se carga (`server.js:10` está comentado) | Aceptada; quitar helmet |
| mongodb 2.2.36 | GHSA-mh5c-679w-hh4r (sin CVE) | H | n/d | n/d | No: hace falta un nombre de colección inválido, y la app usa nombres fijos | Aceptada; migrar el driver |

**Corregidas con el PR #5** (llegaban por `forever`, que nada usaba): 9 C y 34 H, ninguna alcanzable y ninguna en KEV.

| Paquetes (C / H) | CVSS | EPSS máx. |
|---|---|---|
| tar 4.4.8 (1 / 13) | 5.5\*–8.8 | 0.151 |
| minimist 0.0.8, 1.2.0, 1.2.5 (3 / 0); mixin-deep 1.3.1 (1 / 0); set-value 0.4.3, 2.0.0 (2 / 2); fsevents 1.2.9 (2 / 0; GHSA-xv2f-5jw4-v95m sin CVE) | 7.3–9.8 | 0.046 |
| y18n 3.2.1; decode-uri-component 0.2.0 (×2); ini 1.3.5; kind-of 6.0.2; nconf 0.6.9 y 0.10.0; semver 5.7.0; braces 2.3.2; i 0.3.6 (todas H) | 7.3–7.5 (GHSA-qr28-fpjm-wq7f sin CVSS) | 0.696 (y18n) |
| minimatch 3.0.4 (×4); brace-expansion 1.1.11 (×5) (todas H) | 5.3–7.5 | 0.023 |

y18n tiene el EPSS más alto de todo el árbol (0.696, percentil 99.4). Aun así, la prioridad real era baja, porque `forever` no se ejecutaba: el EPSS mide la probabilidad de explotación en general, no en esta app. Por eso la decisión combina EPSS, KEV y alcanzabilidad.

**Caso VEX: swig.** CVE-2023-25345 permite leer archivos locales al renderizar si el atacante controla el nombre o el contenido de la plantilla, y swig no tiene versión corregida.

- **Por qué no afecta a esta app.** Las 24 llamadas a `res.render()` de `app/routes` usan nombres literales o de una lista fija, y las plantillas son archivos del repo.
- **Cómo se declara.** `security/vex/nodegoat.openvex.json` lo marca `not_affected` con la justificación `vulnerable_code_cannot_be_controlled_by_adversary`. Grype (`--vex`) y Trivy lo leen, y el hallazgo pasa a `ignoredMatches`.
- **Cuándo se revisa.** Si alguna plantilla pasa a depender del request.

**SBOM y Dependency-Track.**

- **SBOM.** Syft genera un SBOM CycloneDX en cada PR (artefacto `reportes-sca`). La copia versionada, `security/sbom/nodegoat.cdx.json`, es la del árbol integrado (generada en local con `escanear-local.sh sca`): 130 componentes, los 129 del PR #5 (`pr5-sbom.cdx.json`) más la acción `actions/setup-node`, que entró al workflow con el PR #3.
- **Dependency-Track.** La publicación (`security/scripts/publicar.sh dt`, con la política «Severidad crítica») es un paso manual del equipo, con la instancia local. Se hizo el 2026-12-02 con el SBOM del run del PR #10: Dependency-Track 5.2.1 registra 130 componentes y 65 vulnerabilidades con sus propias fuentes y sin la línea base de Grype (4 críticas, 25 altas, 26 medias y 10 bajas). Evidencias: `security/capturas/dt-proyecto.png` y `dt-politica.png`.

## DAST

**Baseline y escaneo autenticado.** El job `dast` corre en cada PR. Corre ZAP baseline con `.zap/rules.tsv` (48 reglas FAIL, 16 WARN y 2 IGNORE) y el plan autenticado `.zap/plan.yaml`, como `user1`; el gate de este último exige llegar a `/profile`.

**API scan: no aplica.** NodeGoat no expone OpenAPI ni otra definición de API: todas sus rutas son páginas HTML renderizadas en el servidor (`app/routes/index.js`).

**Escaneo completo (activo), solo en local.** Se corrió con `bash security/scripts/escanear-local.sh dast-full` el 2026-12-02 sobre el árbol con las 5 correcciones: ZAP 2.17.1 (Automation Framework), autenticado como `user1`, únicamente contra la instancia propia (`http://localhost:4000` dentro de la red del contenedor). El plan excluye `/logout`, `/signup` y `/research` (esta última hace peticiones salientes con la URL de la petición) y no envía formularios de registro. Duró 9 minutos y la app no se cayó (un solo arranque en el log: `zap-full-resumen.txt`). Resultado: **14 alertas — 4 altas, 3 medias, 2 bajas y 5 informativas**. Reportes: `security/reportes/despues/zap-full.html` y `zap-full.json`.

- Altas: XSS reflejado (40012), XSS basado en DOM (40026, 3 instancias), External Redirect (20019) y Off-site Redirect (10028).
- Medias: sin CSP (10038, 5 instancias), CSP sin directivas de respaldo (10055, 3 instancias) y librería JS vulnerable (10003, 2 instancias).
- Bajas: Application Error Disclosure (90022) e inclusión de JavaScript de otro dominio (10017, el script de livereload del modo desarrollo).
- Lo que el escaneo activo **no** reportó: la inyección `$where` de `/allocations` (solo vio el error 500, regla 90022). Esa la detecta el SAST con la regla propia `nodegoat-mongo-where-interpolation`; es un caso del plan de pentest.
- En local ZAP no actualiza sus complementos, así que evalúa menos reglas pasivas que en el runner de GitHub.

**Los 5 hallazgos DAST más relevantes**

| # | Alerta (regla, riesgo) | Evidencia | Veredicto | Estado |
|---|---|---|---|---|
| 1 | Cross Site Scripting (Reflected) (40012, alto) | Escaneo activo: `POST /login` devuelve tal cual el parámetro `userName` con `"><scrIpt>alert(1);</scRipt>`. La vista lo escribe en `value="{{userName}}"` (`app/views/login.html:110`) y el motor de plantillas tiene `autoescape: false` (`server.js:147`) | Verdadero positivo | Sin corregir. Misma causa raíz que la amenaza AM-06; caso PT-11 del plan de pentest. Solo lo ve el escaneo activo |
| 2 | External Redirect (20019, alto) y Off-site Redirect (10028, alto) | `GET /learn?url=https://…` responde 302 con el destino que manda el cliente (`app/routes/index.js:72`). 10028 aparece también en el baseline de cada PR | Verdadero positivo | Sin corregir (hallazgo H7); 10028 está en WARN con justificación |
| 3 | Missing Anti-clickjacking Header (10020, medio), con 10021, 10037 y 10054 | Baseline "antes": 5 instancias de cada una (`security/reportes/antes/zap-baseline.json`) | Verdadero positivo | **Corregido** en el PR #6: 0 instancias, y las 4 reglas pasaron a FAIL |
| 4 | Content Security Policy (CSP) Header Not Set (10038, medio) y 10055 | 10038: 5 instancias; ninguna página de la app define CSP y las vistas usan scripts en línea. 10055: 3 instancias en respuestas de error de Express (`/allocations`, `/robots.txt`, `/sitemap.xml`), que traen `default-src 'self'` sin `frame-ancestors`, `form-action` ni `base-uri` | Verdadero positivo | Excepción documentada (WARN); definir una CSP es un próximo paso |
| 5 | Vulnerable JS Library (10003, medio) | `vendor/bootstrap/bootstrap.js` (Bootstrap v3.0.0) y `vendor/jquery.min.js` (jQuery v1.10.2), vendorizados en `app/assets/vendor/` (el SCA no los ve porque no están en `package.json`) | Verdadero positivo | Excepción documentada (WARN); plan: gestionarlos como dependencias |

Otros resultados que conviene saber explicar:

- **Falsos positivos:** Source Code Disclosure - SQL (10099) y Dangerous JS Functions (10110) disparan en `/tutorial` y `/tutorial/a1`, que muestran SQL y `eval()` como texto didáctico, no como código de la app.
- **Por confirmar a mano:** Cross Site Scripting (DOM Based) (40026) en `/login` y `/profile` con la carga en el fragmento de la URL; ZAP lo marca con su navegador y queda para el pentest.
- **Verdadero positivo de riesgo bajo:** Application Error Disclosure (90022), `/allocations/:id?threshold=<texto>` responde 500 con el error de la consulta `$where` (hallazgo H6, sin corregir).
