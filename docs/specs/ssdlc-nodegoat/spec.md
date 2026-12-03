# Spec: SSDLC completo sobre NodeGoat (proyecto final Ciberseguridad – Universidad Galileo)

> Slug: `ssdlc-nodegoat` · Fecha: 2026-12-02. Es el día de entrega: se califica el último commit en `main` antes de la hora límite.
> Repo: fork `Esaban17/NodeGoat` (rama `main`). Equipo: Estuardo Saban (26004193) y Luis André Morales (20077954).
> Fuente de verdad: `/Users/esaban/Desktop/Universidad/UNIVERSIDAD GALILEO/Ciberseguridad/proyecto-cyber/Proyecto Final.pdf`.
> ADRs: `docs/decisions/2026-12-02-*.md` (10 archivos; ver "Decisiones").

## Contexto y objetivo

El enunciado pide llevar una aplicación de código abierto por todo el SSDLC, en un fork público con GitHub Actions. Los entregables son:

- madurez SAMM antes y después;
- diseño con ASVS;
- modelo de amenazas STRIDE en Threat Dragon;
- pipeline de 7 etapas con gates reales;
- 5 o más hallazgos corregidos, cada uno con PR de antes y después;
- VEX, Dependency-Track y DefectDojo;
- plan de pentest;
- PDF de 15 a 25 páginas.

La rúbrica vale 20 puntos más 2 extra:

| Criterio | Puntos |
|---|---|
| Pipeline | 6 |
| Diseño | 3 |
| Amenazas | 3 |
| Guardrails | 2 |
| Remediación | 2 |
| Pentest y madurez | 2 |
| Defensa oral | 2 |
| Extra: DAST autenticado y reglas SAST propias | +2 |

Objetivo: llegar a "Excelente" en cada fila con el mínimo de piezas. Dos condiciones de diseño:

- `main` debe quedar **entregable después de cada PR mergeado**: pipeline en verde, README coherente y ningún enlace a archivos inexistentes.
- El orden de merge prioriza por puntos de rúbrica.

**Estado actual verificado** (lectura del repo y `gh api`):

- **Repo:** fork público; `main` = upstream `c5cb68a`; 0 runs de Actions; issues desactivados. No existen `docs/`, `REVIEW.md` ni `CLAUDE.md`.
- **Workflows heredados:** `.github/workflows/e2e-test.yml` y `lint.yml`. No están fijados por SHA, no declaran `permissions` y usan `actions/cache@v2` y `upload-artifact@v2`, que ya fueron retirados.
- **Contenedores:**
  - `Dockerfile` en la raíz: `node:12-alpine`, `npm install --production`, `USER node`, sin HEALTHCHECK.
  - `docker-compose.yml` en la raíz: el servicio `web` hace build de `.` y publica `4000:4000`; base de datos `mongo:4.4`.
- **Dependencias** (`npm audit --package-lock-only`, ejecutado hoy; son datos de npm, no de Grype):
  - runtime: 52 vulnerabilidades (17 critical y 25 high);
  - con dev: 146 vulnerabilidades (40 critical);
  - dependencias directas con hallazgos críticos: `forever` (cadena minimist, nconf, optimist…), `mongodb@2.2.36` con `bson`, `swig` (sin corrección) y `underscore`;
  - `forever` solo lo usa el `Procfile` (Heroku); el código no lo usa.
- **Cuentas semilla:** están en `artifacts/db-reset.js` y en el README (`admin/Admin_123`, `user1/User1_123`, `user2/User2_123`). Son datos públicos de la app, no secretos.
- **Login:** formulario POST `/login` con los campos `userName`, `password` y `_csrf` (hoy vacío, porque csurf está desactivado). Si el login es correcto, redirige a `/dashboard`; el admin va a `/benefits`.
- **Entorno local** (lo informó el coordinador):
  - La red pasa por Zscaler, que inspecciona TLS. Dentro de los contenedores locales fallan `npm`, Semgrep, Trivy y Grype si no se les entrega la CA. El bundle está en `…/proyecto-cyber/.local/ca-bundle.pem`, fuera del repo; es un certificado público. Está **prohibido** desactivar la verificación TLS.
  - La app original corre en `http://localhost:4000` (proyecto compose `nodegoat-base`). **No hay que tocarla.**
  - Instancias de clase disponibles:
    - Dependency-Track 5.2.1 (proyecto `dependency-track`; frontend en 127.0.0.1:8081; apiserver sin puerto publicado).
    - DefectDojo (proyecto `django-defectdojo`; nginx en 8090/8443). Hoy no está levantado.
- **Herramientas locales:**
  - Disponibles: Docker 29, Node 25, Python 3.9 (con openpyxl), Java 17, Terraform 1.10, pandoc, Google Chrome, pdfinfo y gh.
  - No instaladas: semgrep, syft, grype, trivy, checkov, gitleaks, ansible y graphviz.

## Alcance / Fuera de alcance

**Alcance:**

- **Pipeline:** `.github/workflows/devsecops.yml` con 7 jobs y la configuración de los gates.
- **Remediación:** 8 correcciones (G4–G8 y G10–G12), cada una en su propio PR con antes y después. Se exigen 5; las otras 3 son margen.
- **Documentación de seguridad** en `security/`: diseño, modelo de amenazas, SBOM, VEX, política, pentest, madurez, resultados, remediación y PDF.
- **IaC:** Dockerfile y compose endurecidos en `infra/`, y un playbook de Ansible que solo se escribe y se escanea.
- **Puntos extra:** ZAP autenticado en el pipeline y reglas propias de Semgrep.
- **Scripts:** publicación a DT/DD, escaneo local con la CA corporativa y generación del PDF.
- **Mapa de features:** `docs/feature-map.md`.

**Fuera de alcance:**

- Corregir todas las vulnerabilidades de NodeGoat. Es una app de entrenamiento: la deuda restante queda en la línea base, con su justificación.
- Despliegue en la nube, `terraform apply` y `ansible-playbook`.
- Exponer la app, DT o DD a Internet.
- Migrar `mongodb` a 3.x o superior, porque cambia la API.
- Ejecutar el pentest: solo se planifica.
- ZAP API scan: NodeGoat no expone OpenAPI, así que se declara "no aplica".
- Fases de deploy y de E2E en producción del flujo. No aplican porque el enunciado prohíbe exponer la app; la verificación E2E es local, con docker compose desde el branch.
- Configuración de GitHub (secretos, protección de rama, ajustes de Actions, Dependabot y secret scanning, colaboradores). La hace el usuario con los comandos de "Pendientes manuales".

## Requisitos (RF / RNF)

**RF-1 Pipeline en cada PR.**
- Corre en cada `pull_request` hacia `main`.
- Tiene 7 etapas en orden de dependencias: secretos, SAST y SCA → build → IaC+imagen y DAST → publicación.
- Cada etapa publica sus reportes como artefacto, aunque falle.

**RF-2 Gates reales.**
- Cada etapa de seguridad tiene un umbral documentado y termina con código distinto de 0 cuando se cumple.
- Prohibido `|| true`, `continue-on-error` y `--exit-code 0` en un paso que actúe como gate.

**RF-3 SAST.**
- Semgrep con `p/default`, `p/owasp-top-ten` y `.semgrep/`, con salida SARIF.
- Bloquea los hallazgos nuevos de severidad ERROR.
- Las reglas propias se prueban con `semgrep --test`.

**RF-4 SCA.**
- SBOM CycloneDX con Syft en cada run.
- Grype sobre el SBOM, con VEX.
- Grant para licencias.
- Dependabot configurado.

**RF-5 Build.** La imagen se construye una sola vez y pasa como artefacto a los jobs `iac` y `dast`.

**RF-6 IaC e imagen.** Checkov sobre `infra/` y Trivy sobre la imagen.

**RF-7 DAST.**
- Levanta app y Mongo en el runner y verifica que el login funciona.
- Gate: ZAP baseline con `.zap/rules.tsv`.
- Informativo: ZAP Automation Framework autenticado (`.zap/plan.yaml`), con una comprobación de que la autenticación funcionó.

**RF-8 Publicación.**
- Sube el SBOM a DT y los reportes a DefectDojo solo si existen los secretos; si no existen, se omite sin fallar.
- `security/scripts/publicar.sh` sirve igual en local.

**RF-9 Remediación.**
- 5 o más hallazgos corregidos, cada uno en su propio PR.
- El "antes" son runs reales del PR de G1; el "después" es el run del PR de corrección.
- Cada PR quita su entrada de la línea base, o pasa su regla de ZAP a FAIL.

**RF-10 Evidencia de bloqueo.** Dos PR de evidencia, que no se mergean, demuestran que los gates bloquean.

**RF-11 Documentación.** Las 9 secciones del PDF y la estructura de repo exacta que pide el enunciado.

**RF-12 README.** Debe explicar cómo ejecutar todo en local y en CI, el soporte de proxy corporativo (CA extra) y el uso de IA, y nombrar a los integrantes.

**RNF-1 Mínimo privilegio.**
- `permissions: contents: read` a nivel de workflow, y ningún job lo amplía.
- `actions/checkout` con `persist-credentials: false`.

**RNF-2 Todo fijado.**
- Cada acción se fija por SHA de commit.
- Cada imagen de herramienta y cada imagen base se fija por digest.
- Los valores se obtienen con `gh api repos/<owner>/<repo>/git/ref/tags/<tag>` (si el tag es anotado, se resuelve con `gh api repos/<owner>/<repo>/git/tags/<sha>`) y con `docker buildx imagetools inspect <imagen>:<tag>`.
- **Prohibido escribirlos de memoria.** Cada SHA o digest lleva al lado un comentario con el tag legible.

**RNF-3 Sin secretos en el repo ni en las imágenes.**
- La CA corporativa entra solo como secreto opcional de BuildKit o como montaje local.
- Prohibido desactivar la verificación TLS (`strict-ssl=false`, `NODE_TLS_REJECT_UNAUTHORIZED=0`, `--insecure`, `-k`).

**RNF-4 No romper la app.** Después de cada PR que toque código, dependencias o Docker, la app arranca con docker compose y `user1/User1_123` llega a `/dashboard`.

**RNF-5 Duración.** El pipeline completo tarda 20 minutos o menos por PR, y cada job declara `timeout-minutes`.

**RNF-6 Commits y PR.**
- Sin ninguna atribución a IA (ADR `commits-sin-atribucion-ia`).
- Los PR se crean siempre con `gh pr create --repo Esaban17/NodeGoat --base main`.

**RNF-7 Nada inventado.** Todo conteo, CVE, fingerprint y nivel de madurez sale de una ejecución o lectura real, y se cita con el run o el SHA.

## Diseño

### Arquitectura y componentes afectados

```
.github/
  workflows/devsecops.yml        # NUEVO (G1). Se borran e2e-test.yml y lint.yml (G1)
  dependabot.yml                 # NUEVO (G1)
.semgrep/nodegoat.yml            # reglas propias (G1)
.semgrep/nodegoat.js             # fixtures de `semgrep --test` (G1)
.semgrepignore                   # vendor, fixtures y reportes (G1)
.gitleaks.toml                   # reglas por defecto + allowlist de rutas: security/reportes/, security/sbom/ (G1)
.gitleaksignore                  # línea base de secretos (G1; G6 la vacía)
.grype.yaml                      # línea base SCA (G1; G7 y G12 quitan entradas)
.grant.yaml                      # política de licencias (G1)
.checkov.yaml                    # línea base IaC y avisos (G1; G4 quita entradas)
.trivyignore.yaml                # línea base de la imagen (G1; G4 la vacía)
.zap/rules.tsv                   # gate DAST (G1; G8 pasa reglas a FAIL)
.zap/plan.yaml                   # ZAP AF autenticado (G1)
infra/Dockerfile                 # git mv desde la raíz + solo el montaje opcional de la CA (G1); endurecido (G4)
infra/docker-compose.yml         # git mv desde la raíz + image/HOST_PORT/healthcheck/secreto CA (G1); endurecido (G4)
infra/ansible/{site.yml,inventory.example.ini}   # G13
app/security/validate.js         # NUEVO (G5; G10 y G11 añaden funciones)
test/security/validate.prop.test.js  # NUEVO (G5; G10 y G11 añaden propiedades)
security/
  diseño/diseño.md (+ img/*.svg)                # G2
  threat-model/nodegoat.json                    # Threat Dragon v2 (diagramas en G2, amenazas en G3)
  threat-model/amenazas.md                      # tabla y matriz de trazabilidad (G3)
  threat-model/tools/{data.py,dfd.py,render.py,generar.sh}  # adaptados de eventosu-threat-model (G2)
  sbom/nodegoat.cdx.json                        # instantánea (G1; se refresca en G7, G12 y G14)
  vex/nodegoat.openvex.json                     # VEX (G1)
  politica-de-bloqueo.md                        # G1
  pipeline.md                                   # arquitectura y justificación de herramientas (G1)
  pentest-plan.md                               # G9
  madurez.md                                    # SAMM actual y objetivo (G9); después (G14)
  resultados.md                                 # por herramienta, top-5 SAST/DAST, priorización (G14)
  remediacion.md                                # 8 correcciones con PR y excepciones (G14)
  reportes/antes/… y reportes/despues/…         # reportes reales (antes: G1; después: G14)
  capturas/*.png                                # las agrega el usuario (pendientes manuales)
  scripts/publicar.sh                           # G1
  scripts/escanear-local.sh                     # G14
  scripts/generar-pdf.sh                        # G15
  informe/{01-portada-resumen.md,09-cierre.md,estilo.css,pendientes.lua,informe.pdf}  # G15
docs/feature-map.md              # G4
README.md                        # G1 (mínimo) y G14 (completo)
```

**Diseño del workflow `devsecops.yml`.** Es el contrato de G1, y los nombres de los jobs son los nombres de los checks requeridos.

> **Qué es contrato y qué no.** De la tabla siguiente, el contrato es: qué bloquea cada gate, su umbral, el orden de los pasos y el formato de cada reporte. Los flags exactos son orientativos. El implementador los confirma con `--help` de la versión fijada de cada herramienta (por ejemplo, `--pkg-types` frente a `--vuln-type` en Trivy, la sintaxis de `grant check` o los nombres de `--sarif-output` en Semgrep) y deja la versión confirmada en `security/pipeline.md`.

```yaml
name: devsecops
on:
  pull_request:
    branches: [main]
permissions:
  contents: read
concurrency:
  group: devsecops-${{ github.event.pull_request.number }}
  cancel-in-progress: true
env:
  IMAGE: nodegoat:ci
  # Imágenes de herramientas: <repo>:<tag>@sha256:<digest real>, obtenido con `docker buildx imagetools inspect`
  GITLEAKS_IMG: ghcr.io/gitleaks/gitleaks:<v8.x>@sha256:…
  SEMGREP_IMG:  semgrep/semgrep:<1.x>@sha256:…
  SYFT_IMG:     anchore/syft:<v1.x>@sha256:…
  GRYPE_IMG:    anchore/grype:<v0.x>@sha256:…
  GRANT_IMG:    anchore/grant:<v0.x>@sha256:…
  CHECKOV_IMG:  bridgecrew/checkov:<3.x>@sha256:…
  TRIVY_IMG:    aquasec/trivy:<0.x>@sha256:…
  ZAP_IMG:      ghcr.io/zaproxy/zaproxy:stable@sha256:…
jobs:
  secretos:     # etapa 1
  sast:         # etapa 2
  sca:          # etapa 3
  build:        # etapa 4 · needs: [secretos, sast, sca]
  iac:          # etapa 5 · needs: build
  dast:         # etapa 6 · needs: build
  publicacion:  # etapa 7 · needs: [secretos, sast, sca, build, iac, dast] · if: always()
```

**Reglas de orden dentro de cada job:**

- Primero van los pasos de **reporte** y después los **gates**.
- Todo gate que vaya después de otro lleva `if: ${{ !cancelled() }}`, para que en un mismo run se evalúen y reporten todos los gates del job. No es `continue-on-error`: el job termina en rojo si cualquier gate falla.
- La subida de artefactos lleva `if: always()`.
- Todos los jobs usan `runs-on: ubuntu-latest`, `timeout-minutes`, y checkout por SHA con `persist-credentials: false`.
- Los reportes van a `reportes/`, que está en `.gitignore`, y se suben con `actions/upload-artifact` (por SHA) con `retention-days: 30`.

| Job | Pasos (en orden; comandos dentro de `docker run --rm -v "$PWD:/src" -w /src …`) | Gate (código ≠ 0) | Reportes (artefacto) |
|---|---|---|---|
| `secretos` | Gate y reporte en una sola ejecución: `gitleaks dir /src --config .gitleaks.toml --redact --no-banner --report-format json --report-path reportes/gitleaks.json`. Lee `.gitleaksignore` de la raíz. `.gitleaks.toml` extiende las reglas por defecto (`[extend] useDefault = true`) y solo agrega una allowlist de rutas para `security/reportes/` y `security/sbom/`: son salidas de escáneres que se versionan y se reescriben en G7, G12 y G14, así que un fingerprint por línea no sería estable. | cualquier secreto fuera de `.gitleaksignore` y fuera de esas dos rutas | `gitleaks.json` |
| `sast` | Checkout con `fetch-depth: 0`. 1) Reporte: `semgrep scan --config p/default --config p/owasp-top-ten --config .semgrep/ --metrics=off --sarif-output=reportes/semgrep.sarif --json-output=reportes/semgrep.json`, sin `--error` y con todas las severidades. 2) Gate: `semgrep --test .semgrep/`. 3) Gate: `sh -c 'git config --global --add safe.directory /src && semgrep scan <mismos configs> --metrics=off --severity ERROR --error --baseline-commit "$BASE_SHA"'` con `-e BASE_SHA=${{ github.event.pull_request.base.sha }}`. 4) Desde G5, gate de propiedades: `actions/setup-node` (SHA, Node 22), luego `npm install --prefix "$RUNNER_TEMP/fc" fast-check@<versión exacta>` y `NODE_PATH="$RUNNER_TEMP/fc/node_modules" node --test test/security/validate.prop.test.js`. | hallazgo nuevo de severidad ERROR; regla propia que no pasa su test; propiedad que falla | `semgrep.sarif`, `semgrep.json` |
| `sca` | 1) `syft scan dir:/src --exclude './security/**' --exclude './reportes/**' --exclude './.semgrep/**' -o cyclonedx-json=reportes/sbom.cdx.json`. La exclusión de `security/` es obligatoria: el catalogador de SBOM de Syft ingiere los `*.cdx.json` que encuentra en el árbol, y sin excluir esa carpeta el SBOM versionado se recontaría. 2) Reporte: `grype sbom:reportes/sbom.cdx.json -c .grype.yaml --vex security/vex/nodegoat.openvex.json -o json --file reportes/grype.json`, que incluye `ignoredMatches`. 3) Gate: `grype sbom:reportes/sbom.cdx.json -c .grype.yaml --vex security/vex/nodegoat.openvex.json --only-fixed --fail-on critical`. 4) Gate (`!cancelled()`): `grant check reportes/sbom.cdx.json -c .grant.yaml`. | CRITICAL con corrección que no esté ignorado ni marcado `not_affected`; licencia GPL, AGPL o SSPL no exceptuada | `sbom.cdx.json`, `grype.json`, salida de grant |
| `build` | `docker build -f infra/Dockerfile -t "$IMAGE" .` y `docker save "$IMAGE" -o imagen.tar` | falla de build | `imagen` (tar, `retention-days: 1`) |
| `iac` | Descarga `imagen`. 1) Reporte: `trivy image --input imagen.tar --format json -o reportes/trivy-image.json`, con todos los tipos y severidades. 2) Gate y reporte: `checkov -d infra --framework dockerfile ansible --config-file .checkov.yaml -o cli -o json --output-file-path console,reportes`. 3) Gate (`!cancelled()`): `trivy image --input imagen.tar --pkg-types os --severity HIGH,CRITICAL --ignore-unfixed --ignorefile .trivyignore.yaml --vex security/vex/nodegoat.openvex.json --exit-code 1`. | check de Checkov fallido fuera de `soft-fail-on`; HIGH o CRITICAL del SO con corrección, no ignorado | `results_json.json` (Checkov), `trivy-image.json` |
| `dast` | Descarga `imagen` y hace `docker load`. 1) `NODEGOAT_IMAGE=$IMAGE docker compose -f infra/docker-compose.yml up -d --no-build --wait`, que espera el healthcheck de `web`. 2) Gate de humo: `curl -s -o /dev/null -w '%{redirect_url}' -d 'userName=user1&password=User1_123' http://localhost:4000/login` tiene que terminar en `/dashboard`. 3) Gate: `chmod a+w reportes` (ZAP corre como uid 1000) y luego `docker run --network host -v "$PWD/.zap:/zap/wrk/.zap:ro" -v "$PWD/reportes:/zap/wrk/out:rw" $ZAP_IMG zap-baseline.py -t http://localhost:4000 -c .zap/rules.tsv -I -m 2 -r out/zap-baseline.html -J out/zap-baseline.json -x out/zap-baseline.xml`. 4) Informativo (`!cancelled()`): `zap.sh -cmd -autorun /zap/wrk/.zap/plan.yaml`, que deja los reportes en `out/zap-auth.*`. 5) Comprobación de autenticación (`!cancelled()`): ver la nota sobre `/profile` debajo de la tabla. 6) `if: always()`: `docker compose logs` a `reportes/compose.log` y `down -v`. | login roto; alerta con acción FAIL; escaneo autenticado que no llega a una página protegida | `zap-baseline.{html,json,xml}`, `zap-auth.*`, `compose.log` |
| `publicacion` | Checkout y `actions/download-artifact` (SHA; `pattern` excluye `imagen`, `merge-multiple: true`, `path: reportes`). En `env:` del job van `DT_URL`, `DT_API_KEY`, `DD_URL` y `DD_TOKEN` desde `secrets`. Step con `if: env.DT_URL != '' && env.DT_API_KEY != ''` → `security/scripts/publicar.sh dt reportes`. Step con `if: env.DD_URL != '' && env.DD_TOKEN != ''` → `security/scripts/publicar.sh dd reportes`. Step final que escribe en `$GITHUB_STEP_SUMMARY` qué se publicó y qué se omitió. | No es gate. Solo falla si una subida que sí está configurada devuelve error HTTP | resumen del job |

**Notas para el implementador del workflow:**

- **Secretos en condiciones.** `secrets` no se puede usar en el `if:` de un job. Por eso se usa el patrón `env` en el job más `if` en cada step.
- **Jobs saltados.** Si `secretos`, `sast` o `sca` fallan, `build`, `iac` y `dast` quedan "skipped". El merge sigue bloqueado porque el job que falló es un check requerido.
- **Comprobación de autenticación de ZAP (se confirma en la calibración).**
  - Preferida: añadir al plan un job AF `export` (`type: url`, `source: sitestree`, `fileName: out/zap-auth-urls.txt`) y hacer `grep -q '/profile' reportes/zap-auth-urls.txt`.
  - Si la versión fijada de ZAP no tiene ese job, usar `grep -q '/profile' reportes/zap-auth.json` sobre las instancias de alertas. Esto solo es válido mientras alguna alerta pasiva (por ejemplo, la falta de CSP, 10038) siga disparando en todas las páginas. Si se usa, documentar esa dependencia en `pipeline.md`.
  - En cualquier caso, la comprobación tiene que fallar si la autenticación no funcionó: verificarlo cambiando la contraseña en una prueba local.
- **Plan `.zap/plan.yaml`.**
  - Contexto `nodegoat`, con `urls: [http://localhost:4000]` y `excludePaths: ['http://localhost:4000/logout.*']`.
  - Autenticación por formulario: `authentication.method: form`, `loginPageUrl` y `loginRequestUrl` = `http://localhost:4000/login`, `loginRequestBody: userName={%username%}&password={%password%}&_csrf=`.
  - Verificación: `method: response`, `loggedInRegex: '\Qhref="/logout"\E'`, `loggedOutRegex: '\Qid="loginform"\E'`.
  - Usuario: `user1` / `User1_123`. Es la cuenta semilla pública de la app de entrenamiento, no un secreto; la política lo documenta así.
  - Jobs del plan: `spider` (`maxDuration: 2`, `user: user1`), `passiveScan-wait`, `export` (si existe) y `report` (`traditional-html` y `traditional-json`, prefijo `zap-auth`).
  - **Sin escaneo activo en CI.** El `eval` (contributions.js:32) y el `$where` (allocations-dao.js:78) pueden colgar la app. El escaneo activo es local (G14).

### Modelo de datos y migraciones

No cambia el esquema de Mongo:

- G5 y G10 endurecen la validación de entradas (porcentajes y `threshold`) sin cambiar los documentos.
- G6 mueve `cookieSecret` y `cryptoKey` a variables de entorno (`COOKIE_SECRET`, `CRYPTO_KEY`). Si faltan, se usa un valor aleatorio por proceso (`crypto.randomBytes(32).toString("hex")`).
  - Efecto: las sesiones en memoria se invalidan al reiniciar. Es aceptable, porque ya usan MemoryStore.
  - `cryptoKey` solo aparece en código comentado de `profile-dao.js:15-40`, así que no hay datos cifrados que migrar.

No hay migraciones destructivas.

### Contratos (API, eventos, interfaces)

**Rutas HTTP de la app.** Cambia el comportamiento observable en estas:

| Ruta | Antes | Después | Grupo |
|---|---|---|---|
| `POST /contributions` | `eval(req.body.preTax/afterTax/roth)` (`app/routes/contributions.js:32-34`) | `toPercent()`: solo acepta `^\d{1,2}$` y lo convierte a entero; cualquier otra entrada da NaN y la respuesta "Invalid contribution percentages". La suma tope de 30 no cambia. | G5 |
| `GET /allocations/:userId?threshold=` | `$where` con interpolación (`app/data/allocations-dao.js:77-79`) | `toThreshold()`: solo acepta enteros de 0 a 99. La consulta pasa a `{userId, stocks: {$gt: n}}`, sin `$where`. Un valor inválido llega a `callback` como error y se muestra la página de error existente. | G10 |
| `GET /learn?url=` | `res.redirect(req.query.url)` (`app/routes/index.js:70-73`) | `safeRedirect()`: solo redirige si la URL está en una lista explícita. Hoy la lista tiene un único enlace, la URL de Khan Academy de `app/views/layout.html:62`. Cualquier otra URL va a `/dashboard`. | G11 |
| Todas | `X-Powered-By: Express`; sin `X-Content-Type-Options` ni `X-Frame-Options`; cookie de sesión sin `SameSite` | `app.disable("x-powered-by")`; un middleware pone `X-Content-Type-Options: nosniff` y `X-Frame-Options: DENY`; la cookie lleva `httpOnly: true, sameSite: "lax"` (`server.js:42`, `:67-102`) | G8 |

**Interfaz nueva `app/security/validate.js`**: módulo CommonJS sin dependencias.

```js
toPercent(value)   // -> número entero 0..99 o NaN. Nunca evalúa código.
toThreshold(value) // -> entero 0..99, o null si no es válido.
safeRedirect(url)  // -> url si está en ALLOWED_REDIRECTS, si no "/dashboard".
```

**Variables de entorno nuevas** (G6):

| Variable | Si falta | Uso |
|---|---|---|
| `COOKIE_SECRET` | valor aleatorio por proceso | secreto de la cookie de sesión |
| `CRYPTO_KEY` | valor aleatorio por proceso | solo código comentado en `profile-dao.js` |
| `ZAP_API_KEY` | vacío | solo `test/security/profile-test.js`, vía `config.zapApiKey` |

En ningún caso queda un valor fijo en el repo.

**Script `security/scripts/publicar.sh <dt|dd> <dir-reportes>`.**

- Usa `set -euo pipefail` y `curl --fail-with-body`.
- **`dt`**: `POST $DT_URL/api/v1/bom` con la cabecera `X-Api-Key: $DT_API_KEY` y multipart con `autoCreate=true`, `projectName=nodegoat`, `projectVersion=${VERSION:-$GITHUB_SHA o git rev-parse --short HEAD}` y `bom=@<dir>/sbom.cdx.json`.
- **`dd`**: `POST $DD_URL/api/v2/import-scan/` con `Authorization: Token $DD_TOKEN`, `auto_create_context=true`, `product_type_name=Universidad`, `product_name=NodeGoat` y `engagement_name=devsecops-<fecha o run>`. Un `scan_type` por archivo:

  | Archivo | `scan_type` |
  |---|---|
  | `gitleaks.json` | `Gitleaks Scan` |
  | `semgrep.sarif` | `SARIF` |
  | `grype.json` | `Anchore Grype` |
  | `results_json.json` | `Checkov Scan` |
  | `trivy-image.json` | `Trivy Scan` |
  | `zap-baseline.xml` | `ZAP Scan` |

  Los nombres se verifican contra `GET $DD_URL/api/v2/test_types/` de la instancia real.
- Los valores de texto van con `--form-string`. Solo los archivos van con `-F`.
- Si `EXTRA_CA_BUNDLE` existe, se pasa como `--cacert`.
- Nunca imprime los tokens.

**Script `security/scripts/escanear-local.sh [etapa|todo]`** (G14).

- Ejecuta en local los mismos comandos e imágenes del workflow. Lee las imágenes del bloque `env:` del workflow con `grep`, para no duplicar los digests.
- Si `EXTRA_CA_BUNDLE` apunta a un archivo, lo monta en `/etc/ssl/extra-ca.pem:ro` y exporta `SSL_CERT_FILE`, `REQUESTS_CA_BUNDLE` y `NODE_EXTRA_CA_CERTS` dentro de cada contenedor.
- Usa `COMPOSE_PROJECT_NAME=nodegoat-local` y `HOST_PORT=4100` por defecto, para no chocar con `nodegoat-base`, que ocupa el 4000.

**Build local detrás de Zscaler** (G1 lo introduce; G4 lo mantiene).

- Comando: `docker build --secret id=extra_ca,src="$EXTRA_CA_BUNDLE" -f infra/Dockerfile .`
- Compose: `build.secrets: [extra_ca]` y, a nivel superior, `secrets: {extra_ca: {file: ${EXTRA_CA_BUNDLE:-/dev/null}}}`.
- Dockerfile: `# syntax=docker/dockerfile:1` y, en el paso que instala dependencias:

  ```
  RUN --mount=type=secret,id=extra_ca,required=false \
      if [ -s /run/secrets/extra_ca ]; then export NODE_EXTRA_CA_CERTS=/run/secrets/extra_ca; fi; \
      <comando de instalación>
  ```

  En G1 el comando de instalación es el original, `npm install --production --no-cache`. En G4 pasa a ser `npm ci --omit=dev --ignore-scripts --no-audit --no-fund`.

### Errores, seguridad y permisos

- **Permisos del token.**
  - `contents: read` global; ningún job pide más.
  - No se sube SARIF a code scanning, porque exigiría `security-events: write`. Queda en "próximos pasos".
- **Secretos del CI** (`DT_URL`, `DT_API_KEY`, `DD_URL`, `DD_TOKEN`).
  - Solo se leen en `publicacion` y nunca se imprimen.
  - Los PR de forks externos y de Dependabot no los reciben, así que la publicación se omite.
- **ZAP.**
  - Solo escanea `http://localhost:4000`, que es el contenedor propio, en el runner o en local. Prohibido apuntar a cualquier otro host.
  - `escanear-local.sh` falla si el objetivo no es `localhost` ni `127.0.0.1`.
  - Las credenciales del escaneo autenticado son de la cuenta semilla pública (`user1`).
- **Mensajes de los gates.**
  - El mensaje de cada gate debe permitir identificar el hallazgo: archivo y línea, ID de regla o CVE.
  - La política explica cómo pedir una excepción: un PR que edita la línea base, con justificación y revisión.
- **Login roto.** El job `dast` falla antes de ZAP y sube `compose.log`.
- **Grupos `⚠ parada`** (ADR `paradas-aprobadas-y-acciones-manuales`):
  - Son G1 (secretos y permisos del CI), G4 y G13 (IaC) y G6 (secretos).
  - Están aprobados para merge automático con el CI en verde.
  - La configuración de GitHub la hace el usuario.

## Decisiones (y alternativas descartadas)

Las decisiones con alternativas reales tienen su ADR en `docs/decisions/`:

| ADR | Estado | Resumen |
|---|---|---|
| `2026-12-02-aplicacion-nodegoat-fork.md` | Aceptada (usuario) | NodeGoat sobre el fork; todo PR con `--repo Esaban17/NodeGoat` |
| `2026-12-02-publicacion-dt-defectdojo-condicional.md` | Aceptada (usuario) | Se reutilizan las instancias locales; job condicional; los artefactos siempre se suben |
| `2026-12-02-paradas-aprobadas-y-acciones-manuales.md` | Aceptada (usuario) | Auto-merge de los grupos `⚠`; la configuración de GitHub la ejecuta el usuario |
| `2026-12-02-commits-sin-atribucion-ia.md` | Aceptada (usuario) | Sin `Co-Authored-By`; el uso de IA se declara en el README |
| `2026-12-02-herramientas-por-etapa.md` | Propuesta | Gitleaks, Semgrep, Syft/Grype/Grant, Checkov, Trivy y ZAP, como imágenes fijadas por digest |
| `2026-12-02-gates-trinquete-con-linea-base.md` | Propuesta | Bloquear lo nuevo; línea base calibrada que solo decrece |
| `2026-12-02-iac-dockerfile-compose-ansible-checkov.md` | Propuesta | `infra/` con Dockerfile, compose y Ansible; escaneo con Checkov |
| `2026-12-02-imagen-base-node22-alpine.md` | Propuesta | node:22-alpine por digest, sin npm en runtime; respaldo documentado con node:12 |
| `2026-12-02-pdf-pandoc-chrome.md` | Propuesta | PDF generado con pandoc y Chrome headless desde los markdown |
| `2026-12-02-eliminar-workflows-heredados.md` | Propuesta | Se borran `e2e-test.yml` y `lint.yml` |
| `2026-12-02-minimist-via-swig-excepcion.md` | Aceptada (equipo) | minimist 0.0.10 (vía swig → optimist) queda como excepción en `.grype.yaml`; enmienda G7-AC2 |

Decisiones menores, sin ADR propio:

- **SBOM de runtime.** El SBOM sale del directorio, a partir del lockfile, y describe las dependencias de runtime, que son las que van en la imagen.
  - Si la versión fijada de Syft incluye devDependencies, se configura para excluirlas (`SYFT_JAVASCRIPT_INCLUDE_DEV_DEPENDENCIES=false` o el equivalente de esa versión).
  - La AC lo comprueba: `cypress` no aparece en el SBOM.
  - `security/`, `reportes/` y `.semgrep/` se excluyen siempre del escaneo de Syft.
- **Licencias con Grant.** El lockfile v2 trae 504 entradas `"license"`. Si la versión fijada de Grant no lee las licencias del SBOM de Syft, se sustituye por `trivy fs --scanners license --severity HIGH,CRITICAL --exit-code 1` sobre `node_modules`, instalado con `npm ci --omit=dev --ignore-scripts` en el mismo job. Se registra en `pipeline.md`.
- **Gitleaks: allowlist de rutas.** Cubre solo `security/reportes/` y `security/sbom/`: son salidas de escáneres, ya redactadas o sin secretos, que se reescriben en varios grupos. Los archivos fuente que esas salidas citan se escanean en su ubicación original. La limitación queda documentada en la política.
- **Un solo módulo de validadores** (`app/security/validate.js`). Permite pruebas de propiedades sin Mongo. El costo es que G5, G10 y G11 van en serie.
- **Exclusiones de `.semgrepignore`.**
  - `app/assets/vendor/`: librerías minificadas de terceros. El jQuery vendorizado queda como excepción documentada, porque el SCA no lo ve.
  - `.semgrep/`: fixtures de las reglas propias.
  - `security/reportes/`.
  - `test/e2e/`.
- **Soporte de CA desde G1.** El montaje opcional de la CA entra en G1 sin endurecer nada. Sin él, ningún grupo podría verificar E2E en local antes de G4. El cambio no altera los hallazgos de Checkov ni de Trivy del "antes".

## Estrategia de pruebas (unitarias, integración y verificación E2E local y en producción)

- **Pruebas de reglas SAST:** `semgrep --test .semgrep/`, con fixtures marcados `// ruleid:` y `// ok:`. Corren en el job `sast` desde G1.
- **Propiedades (invariantes):** `node --test test/security/validate.prop.test.js` con fast-check. Corren en el job `sast` desde G5.
- **Integración en CI:** en cada PR, el job `dast` levanta app y Mongo con la imagen recién construida y prueba que el login llega a `/dashboard`.
- **E2E local** (e2e-verifier, Playwright):
  - Levantar desde el branch:

    ```bash
    COMPOSE_PROJECT_NAME=nodegoat-<grupo> HOST_PORT=4100 EXTRA_CA_BUNDLE=…/.local/ca-bundle.pem \
      docker compose -f infra/docker-compose.yml up -d --build --wait
    ```

  - Correr los flujos de `docs/feature-map.md` que toca el grupo, y siempre FM-01. Hasta que G4 cree el archivo, los flujos se toman de este spec.
  - **Nunca** usar el puerto 4000 ni el proyecto `nodegoat-base`.
- **Pruebas de los gates:** los PR de evidencia (G16) son la prueba negativa de cada gate.
- **Producción:** no aplica. No hay despliegue, porque el enunciado prohíbe exponer la app.
- **Sin sleeps, sin `.skip` y sin reintentos.**
  - El arranque se espera con `--wait` y healthcheck.
  - El `sleep 2` dentro del bucle `until nc` del compose ya existe en upstream (espera a Mongo) y se mantiene.

## Invariantes (reglas que nunca deben romperse; cada una se cubre con pruebas de propiedades: fast-check / Hypothesis / FsCheck)

| ID | Invariante | Cobertura |
|---|---|---|
| I1 | Para cualquier string o valor arbitrario, `toPercent(x)` devuelve NaN o un entero en [0,99], y nunca ejecuta código. Ejemplos: con `"process.exit(1)"` el proceso sigue vivo; `"1+1"` devuelve NaN. | fast-check `fc.anything()` / `fc.string()` (G5) + regla Semgrep `nodegoat-eval-request` |
| I2 | `toThreshold(x)` devuelve null o un entero en [0,99]. Para todo entero `n` en [0,99], `toThreshold(String(n)) === n`. | fast-check (G10) + regla `nodegoat-mongo-where-interpolation` |
| I3 | Para cualquier string `u`, `safeRedirect(u)` pertenece a `ALLOWED_REDIRECTS ∪ {"/dashboard"}`. | fast-check con `fc.webUrl()` y `fc.string()` (G11) + regla `nodegoat-open-redirect-request` |
| I4 | No hay secretos en el árbol fuera de `.gitleaksignore` y de la allowlist de rutas de salidas de escáneres. Después de G6, `.gitleaksignore` queda sin entradas activas y la allowlist sigue siendo solo `security/reportes/` y `security/sbom/`. | gate `secretos` + revisión del diff de `.gitleaks.toml` |
| I5 | La imagen corre con un usuario distinto de root, sin npm en runtime y con la base fijada por digest. | Checkov (CKV_DOCKER_3/8, CKV_DOCKER_7) + AC de G4 (`docker run --rm --entrypoint sh $IMAGE -c 'id -u; command -v npm'`) |
| I6 | Las líneas base solo decrecen. Ningún PR de corrección añade entradas, y todo PR que añada una incluye su justificación. | revisión por grupo + diffs de G4 a G12 |

## Pruebas diferenciales (solo si es migración o refactor grande: qué comparar entre lo viejo y lo nuevo, y diferencias aprobadas)

Solo aplica a G4: cambio de imagen base de node:12 a node:22 y endurecimiento. Se compara la app original (`nodegoat-base`, puerto 4000) contra la del branch (puerto 4100) con las mismas peticiones:

- `GET /`, `/login`, `/signup`, `/tutorial` y `/tutorial/a1`: mismo código de estado.
- `POST /login`:
  - user1 → 302 a `/dashboard`;
  - admin → 302 a `/benefits`;
  - contraseña inválida → 200 con "Invalid password".
- Con sesión iniciada, `GET` a `/dashboard`, `/contributions`, `/allocations/2`, `/memos`, `/profile`, `/benefits` y `/research` → 200.

Diferencias aprobadas:

- desaparecen `npm` y `yarn` de la imagen;
- el proceso arranca con `node server.js`;
- el puerto se publica solo en 127.0.0.1.

Las cabeceras cambian en G8, no en G4.

## Flujos del mapa de features (IDs que la feature toca, agrega o cambia; pasos nuevos con selectores y resultado esperado)

`docs/feature-map.md` no existe todavía; lo crea G4 con estos flujos. La base de las URLs es `http://localhost:${HOST_PORT}`.

| ID | Flujo | Pasos y selectores | Resultado esperado | Grupos |
|---|---|---|---|---|
| FM-01 | Login | `/login`; `#userName`=`user1`, `#password`=`User1_123`; clic en `#loginform button[type=submit]` | la URL termina en `/dashboard`; existe `#logout-menu-link` | todos (humo) |
| FM-02 | Login inválido | `/login`; `#userName`=`user1`, `#password`=`x`; enviar | sigue en `/login` y se ve el texto de error | G4 |
| FM-03 | Contribuciones válidas | después de FM-01: `#contributions-menu-link`; `input[name=preTax]`=`10`, `input[name=roth]`=`5`, `input[name=afterTax]`=`5`; enviar `form[action="/contributions"] button[type=submit]` | mensaje de éxito y valores guardados | G5 |
| FM-04 | Contribución maliciosa | igual que FM-03, con `preTax`=`process.exit(1)` | "Invalid contribution percentages"; la app sigue respondiendo (FM-01 vuelve a pasar) | G5 |
| FM-05 | Allocations con umbral | después de FM-01: `#allocations-menu-link`; `input[name=threshold]`=`10`; enviar | se ve la tabla. Con `threshold`=`0';while(true){}'` la respuesta llega en menos de 5 s, muestra la página de error y la app sigue viva | G10 |
| FM-06 | Learning resources | después de FM-01: `GET /learn?url=<URL de Khan Academy de layout.html:62>` | 302 a esa URL. En cambio, `GET /learn?url=https://evil.example/` da 302 a `/dashboard` | G11 |
| FM-07 | Cabeceras de seguridad | `GET /login` | sin `X-Powered-By`; con `X-Content-Type-Options: nosniff` y `X-Frame-Options: DENY`; `Set-Cookie` con `SameSite=Lax` y `HttpOnly` | G8 |
| FM-08 | Memos | después de FM-01: `#memos-menu-link`; `textarea[name=memo]`=`**hola**`; enviar | el memo se muestra con negrita (marked sigue funcionando) | G12 |
| FM-09 | Logout | `#logout-menu-link` | redirige a `/`; después, `/dashboard` redirige a `/login` | G4 |

## Riesgos y mitigación

| Riesgo | Mitigación |
|---|---|
| Se acaba el plazo con el pipeline a medias | G1 va primero y se sostiene solo: con G1 mergeado ya se cumplen Pipeline (6) y casi todo Guardrails (2). Si dos horas después de empezar G1 sigue sin estar en verde, el AF autenticado pasa a G14 y G1 sale sin él. |
| Actions deshabilitado en el fork (0 runs) | Pendiente manual P1, **antes** de abrir el PR de G1. |
| El PR se crea contra OWASP/NodeGoat | Usar siempre `--repo Esaban17/NodeGoat --base main`; el revisor lo verifica. |
| La calibración necesita varios runs | Está previsto. El run 1 calibra las etapas 1–3; `build`, `iac` y `dast` quedan saltadas hasta que esas tres pasen. El run 2 calibra las etapas 5–6. El run 3 debe salir en verde. Cada run tarda menos de 20 minutos. |
| Node 22 rompe `mongodb@2.2.36` | Respaldo del ADR: node:12-alpine fijada por digest, con el mismo endurecimiento y la excepción documentada. Decide la AC de login. |
| `npm audit fix` (G12) rompe la app | Solo cambios dentro de semver y de runtime (`--omit=dev`, nunca `--force`). FM-01, FM-03 y FM-08 antes del PR. Si se rompe, G12 se descarta: es margen. |
| Muchas entradas en la línea base de Trivy (imagen node:12) | Se aceptan si salen de la salida real (Q4). G4 las elimina. |
| Un hallazgo elegido no lo detecta la herramienta esperada | Hay 8 candidatos para 5 cupos. Regla de sustitución: si la calibración de G1 no confirma el detector esperado, se usa el que sí lo reporta (por ejemplo, la regla propia de Semgrep). Si ninguna herramienta lo reporta, el grupo se descarta y entra otro candidato. |
| Zscaler bloquea las herramientas en local | Se monta el bundle de CA; TLS nunca se desactiva. La calibración usa como fuente de verdad los artefactos del run de GitHub. |
| Syft o Gitleaks recogen los archivos versionados en `security/` | Exclusiones de ruta en Syft y allowlist de rutas en Gitleaks desde G1 (ver tabla del workflow). |
| Conflictos de merge entre PRs paralelos | Cada archivo de línea base tiene un grupo dueño (tabla siguiente). Los grupos que comparten archivos van en serie: G5→G10→G11 y G7→G12. |
| La protección de rama impide el auto-merge | Se activa (P7) después del último PR de contenido. Después de eso, todo PR (enlaces de G16, PDF final con capturas) necesita la aprobación del otro integrante (Q2). |
| Faltan las capturas de DT y DD | Son pendientes manuales (P4 y P6) con los pasos exactos. El PDF muestra "PENDIENTE" hasta que existan. |
| `security/diseño` con ñ (normalización Unicode en macOS) | Verificar que `core.precomposeunicode` esté en true. AC de G2 contra la API de GitHub. |

**Dueños de los archivos compartidos**

| Archivo | Lo crea | Ediciones posteriores |
|---|---|---|
| `.github/workflows/devsecops.yml` | G1 | G5 (step de propiedades) |
| `.gitleaks.toml` | G1 | ninguna |
| `.gitleaksignore` | G1 | G6 (la vacía) |
| `.grype.yaml` | G1 | G7, luego G12 (en serie) |
| `.checkov.yaml`, `.trivyignore.yaml` | G1 | G4 |
| `.zap/rules.tsv` | G1 | G8 |
| `infra/Dockerfile`, `infra/docker-compose.yml` | G1 (mv + CA) | G4 |
| `package.json`, `package-lock.json` | — | G1 (scripts), G7, G12 (en serie) |
| `security/sbom/nodegoat.cdx.json` | G1 | G7, G12, G14 (en serie) |
| `README.md` | G1 | G14 |
| `security/threat-model/tools/*` | G2 | G3 |
| `app/security/validate.js`, `test/security/validate.prop.test.js` | G5 | G10, G11 (en serie) |

## Hallazgos a corregir (8 candidatos; se exigen 5)

Reglas que aplican a todos los hallazgos:

- El "antes" son los runs de calibración del PR de G1: artefactos más la copia en `security/reportes/antes/`.
- El "después" es el run del PR de corrección.
- El detector esperado se confirma en la calibración de G1; si no se confirma, aplica la regla de sustitución de "Riesgos".

| # | Grupo | Hallazgo (archivo:línea) | Herramienta esperada | Corrección | Línea base que se quita |
|---|---|---|---|---|---|
| H1 | G4 | Dockerfile sin HEALTHCHECK, base `node:12-alpine` EOL sin digest, npm/yarn en runtime (`Dockerfile:1,9`; tras G1, `infra/Dockerfile`) | Checkov (CKV_DOCKER_2, …) + Trivy imagen | ADR `imagen-base-node22-alpine` | entradas de `.checkov.yaml` y todo `.trivyignore.yaml` |
| H2 | G5 | SSJS injection con `eval()` sobre `req.body` (`app/routes/contributions.js:32-34`) | Semgrep (`p/default` y regla propia `nodegoat-eval-request`, ERROR) | `toPercent()` | ninguna: Semgrep usa `--baseline-commit`; el SARIF completo pasa de N a N−k |
| H3 | G6 | Secretos embebidos: llave privada RSA `artifacts/cert/server.key:1` (cert autofirmado vencido en 2016, sin uso: `server.js:24-27` está comentado); `zapApiKey` en `config/env/development.js:6` y `config/env/test.js:6`; `cookieSecret`/`cryptoKey` en `config/env/all.js:8-9` | Gitleaks (private-key, generic-api-key) + Semgrep (hardcoded secret de express-session) | borrar `artifacts/cert/` y pasar los valores a env con fallback aleatorio | todo `.gitleaksignore` |
| H4 | G7 | `forever@^2.0.0` (`package.json:15`) sin uso en el código; trae la cadena crítica minimist/nconf/optimist/flatiron/mixin-deep/set-value/union-value/fsevents/tar (npm audit: 7+ critical) | Grype | quitar `forever`; `Procfile:1` → `web: node server.js` | entradas de la cadena en `.grype.yaml` |
| H5 | G8 | Cabeceras ausentes y cookie sin SameSite (`server.js:42` comentado, `server.js:78-102`) | ZAP baseline (IDs esperados 10037, 10021, 10020 y 10054; se confirman en la calibración) | `app.disable("x-powered-by")`, middleware de cabeceras y opciones de cookie | en `.zap/rules.tsv` esos IDs pasan de WARN a FAIL |
| H6 | G10 | NoSQL/SSJS injection con `$where` e interpolación de `threshold` (`app/data/allocations-dao.js:77-79`) | regla propia de Semgrep `nodegoat-mongo-where-interpolation` (ERROR) | `toThreshold()` + `$gt` | ninguna (SARIF completo) |
| H7 | G11 | Open redirect (`app/routes/index.js:72`) | Semgrep (`express-open-redirect` en `p/owasp-top-ten`) + regla propia | `safeRedirect()` con lista permitida | ninguna (SARIF completo) |
| H8 | G12 | `marked@0.3.5` con XSS (`package.json:17`, usado en `app/views/memos.html:31`) + críticos transitivos corregibles dentro de semver (`underscore`, `proxy-addr` vía `express`, …) | Grype | `npm audit fix --omit=dev` sin `--force` (marked → 0.3.19 según npm) | las entradas resueltas de `.grype.yaml` |

**Fuera de corrección, como excepción documentada** (en `politica-de-bloqueo.md` y `remediacion.md`):

- **`swig`** (crítico, sin corrección disponible).
  - Se declara en VEX como `not_affected`, con justificación `vulnerable_code_cannot_be_controlled_by_adversary`: todas las llamadas a `res.render()` usan nombres de plantilla literales, y las plantillas son archivos del repo.
  - El implementador lo confirma con `grep -rn "res.render(" app/routes` y cita el advisory real (GHSA-2rq5-699j-x7p6 y su CVE).
- **`bson` / `mongodb@2`.**
  - La corrección requiere un salto de versión mayor.
  - Opciones: excepción con plan de migrar el driver, o `overrides` de `bson` a 1.1.x si la calibración lo exige y FM-01 pasa.
  - Tiene alcance real (hay un body parser JSON activo), así que **no** es candidato a VEX.
- **Vulnerabilidades intencionales que quedan en la línea base de Semgrep** (`--baseline-commit`) y en `rules.tsv`. Todas son casos del plan de pentest:
  - SSRF: `research.js:15-16`.
  - IDOR: `allocations.js:16-18`.
  - XSS por `autoescape: false`: `server.js:137`.
  - Contraseñas en texto plano: `user-dao.js:25`.
  - CSRF desactivado: `server.js:104-113`.
  - `/benefits` sin `isAdmin`: `index.js:55-56`.

## Grupos de tareas

### Reglas comunes a todos los grupos

- Un branch por grupo: `ssdlc/gN-<slug>`.
- Commits sin ninguna atribución a IA.
- El PR se crea con `gh pr create --repo Esaban17/NodeGoat --base main`.
- La descripción del PR lleva una sección "Antes / Después" con enlaces a los runs y a los artefactos, y una tabla de entradas de línea base añadidas o quitadas.
- Antes de abrir el PR, E2E local en el puerto 4100 con la CA.
- Los SHA y digests se obtienen con `gh api` o `docker buildx imagetools inspect`.

### Orden y paralelismo

> **Cierre (2026-12-02).** G10, G11, G12 y G13 no se implementaron (ADR `alcance-cinco-correcciones`); G9, G14 y G15 se entregan juntos en el branch `ssdlc/cierre`. En G15 no existe `pendientes.lua`: lo reemplaza `security/informe/armar.py` (ADR `pdf-armador-python`).

**Orden de merge:** G1 → G2 → G3 → G4 → G5 → G6 → G7 → G8 → G9 → G10 → G11 → G12 → G13 → G14 → G15. G16 queda abierto y no se mergea.

**Paralelismo:**
- G2, G3 y G9 (solo documentación) pueden avanzar en paralelo con G1; entre sí van en serie.
- Después de G1, G4, G5, G6, G7 y G8 pueden ir en paralelo: sus archivos son disjuntos.
- G10 y G11 van detrás de G5; G12 va detrás de G7.

### G1 — Pipeline DevSecOps de 7 etapas, línea base calibrada y política de bloqueo  (depende de: P1)
- **Tareas:**
  1. **Mover la infraestructura a `infra/`, sin endurecer.**
     - `git mv Dockerfile infra/Dockerfile`. Solo se añade `# syntax=docker/dockerfile:1` y el `RUN --mount=type=secret,id=extra_ca,required=false` alrededor del `npm install --production --no-cache` original. Nada más cambia.
     - `git mv docker-compose.yml infra/docker-compose.yml` con estos cambios: `build: {context: .., dockerfile: infra/Dockerfile, secrets: [extra_ca]}`, `image: ${NODEGOAT_IMAGE:-nodegoat:local}`, `ports: ["127.0.0.1:${HOST_PORT:-4000}:4000"]`, `healthcheck` del web con `node -e` contra `/login`, y `secrets` a nivel superior.
     - En `package.json`, `start-infra` y `stop-infra` pasan a `docker compose -f infra/docker-compose.yml …`.
     - `.dockerignore` se queda en la raíz, que sigue siendo el contexto de build.
  2. Borrar `.github/workflows/e2e-test.yml` y `lint.yml`.
  3. Crear `devsecops.yml` según la tabla de diseño, con el orden "reporte → gate" y `!cancelled()` en los gates encadenados. Todas las acciones e imágenes van fijadas por SHA o digest reales.
  4. **Reglas propias en `.semgrep/nodegoat.yml`**, todas con severidad ERROR y metadatos `cwe` y `owasp`:
     - `nodegoat-eval-request`: `eval`, `Function` o `setTimeout(string)` con datos de `req.*`.
     - `nodegoat-mongo-where-interpolation`: `{$where: \`…${…}…\`}`.
     - `nodegoat-open-redirect-request`: `res.redirect(req.query|body|params…)`.
     - `nodegoat-ssrf-request-url`: `needle` o `http.get(...)` con una URL derivada de `req.*`.

     Fixtures en `.semgrep/nodegoat.js` y exclusiones en `.semgrepignore`.
  5. **Archivos de configuración de los gates:**
     - `.gitleaks.toml`: `useDefault = true` y la allowlist de rutas `security/reportes/` y `security/sbom/`.
     - `.gitleaksignore`.
     - `.grype.yaml`.
     - `.grant.yaml`: deny `*GPL*`, `*AGPL*` y `SSPL*`.
     - `.checkov.yaml`: `soft-fail-on` para buenas prácticas menores, cada una con un comentario; `skip-check` para deuda con plan.
     - `.trivyignore.yaml`.
     - `.zap/rules.tsv` y `.zap/plan.yaml`.
  6. `security/vex/nodegoat.openvex.json` (OpenVEX v0.2.0) con la declaración de `swig`. La purl tiene que coincidir con la del SBOM.
  7. **Calibración, en varios runs.**
     1. Abrir el PR con las líneas base vacías y `rules.tsv` generado con `zap-baseline.py -g` en local contra el puerto 4100.
     2. **Run 1**: falla en `secretos`, `sast` y/o `sca`; `build`, `iac` y `dast` quedan saltados. Este es el "antes" de las etapas 1–3: anotar su URL.
     3. Bajar los artefactos con `gh run download <id> --repo Esaban17/NodeGoat -D <scratch>` y llenar `.gitleaksignore`, `.grype.yaml` y `.grant.yaml` **solo** con la salida real.
     4. **Run 2**: corren `build`, `iac` y `dast`. Es el "antes" de las etapas 5–6: anotar su URL. Calibrar `.checkov.yaml`, `.trivyignore.yaml` y `rules.tsv`.
     5. Criterio para `rules.tsv`:
        - FAIL: toda regla de riesgo High, y las Medium que no disparan.
        - WARN: las que disparan hoy, con justificación y grupo destino.
        - IGNORE: solo ruido informativo (comentarios sospechosos, timestamps), con justificación.
     6. Cada entrada de línea base lleva su justificación y su destino, sea el grupo que la resuelve (`# deuda → G7`) o el motivo de la excepción.
     7. **Run 3** o siguientes: en verde.
     8. Copiar los reportes de los runs "antes" a `security/reportes/antes/` (los de gitleaks, redactados) y el SBOM a `security/sbom/nodegoat.cdx.json`.
  8. `.github/dependabot.yml`: ecosistemas `npm` (`/`), `github-actions` (`/`) y `docker` (`/infra`); `schedule: weekly`; `open-pull-requests-limit: 2`.
  9. `security/scripts/publicar.sh`, según su contrato. Probarlo en local contra DT si la API responde (P3); si no responde, dejar constancia en el PR.
  10. **`security/politica-de-bloqueo.md`:**
      - tabla por herramienta: qué bloquea, qué avisa, mecanismo de línea base y cómo se pide una excepción;
      - excepciones vigentes, cada una con el grupo que la resuelve;
      - URLs de los runs "antes";
      - limitación de gitleaks en modo `dir` y la allowlist de rutas;
      - credenciales semilla de ZAP;
      - KEV y EPSS: se revisan a mano en la tabla de priorización (solo avisan).
  11. **`security/pipeline.md`:**
      - jobs y `needs`;
      - herramienta elegida y por qué;
      - qué archivos produce cada job;
      - versiones confirmadas de cada herramienta;
      - cómo reproducir en local.
  12. **`README.md` mínimo** (al inicio): integrantes, qué es el proyecto, enlace a `security/`, cómo correr el pipeline (PR a `main`), sección "Uso de IA", comandos de Docker apuntando a `infra/` y uso de `EXTRA_CA_BUNDLE`.
  13. Añadir `reportes/` a `.gitignore`.
- **Archivos:** `.github/workflows/{devsecops.yml,e2e-test.yml(borrar),lint.yml(borrar)}`, `.github/dependabot.yml`, `.semgrep/{nodegoat.yml,nodegoat.js}`, `.semgrepignore`, `.gitleaks.toml`, `.gitleaksignore`, `.grype.yaml`, `.grant.yaml`, `.checkov.yaml`, `.trivyignore.yaml`, `.zap/{rules.tsv,plan.yaml}`, `infra/Dockerfile` (mv + CA), `infra/docker-compose.yml` (mv + cambios), `.dockerignore`, `.gitignore`, `package.json` (scripts), `security/{politica-de-bloqueo.md,pipeline.md}`, `security/vex/nodegoat.openvex.json`, `security/sbom/nodegoat.cdx.json`, `security/reportes/antes/*`, `security/scripts/publicar.sh`, `README.md`.
- **Complejidad:** alta (implementer-opus)
- **Riesgo:** ⚠ parada. Toca secretos del CI (lectura condicional), permisos del token e IaC. Está aprobado para auto-merge con el CI en verde (ADR `paradas-aprobadas-y-acciones-manuales`). No ejecuta ninguna configuración de GitHub.
- **Criterios de aceptación:**
  - G1-AC1 `[E2E]` En el PR, el workflow `devsecops` tiene 7 jobs (`secretos`, `sast`, `sca`, `build`, `iac`, `dast`, `publicacion`). `build` depende de los 3 primeros, e `iac` y `dast` dependen de `build`. El último run está en verde.
  - G1-AC2 `[E2E]` En el mismo PR hay runs anteriores en rojo sin línea base que, entre todos, cubren las 6 etapas con gate (al menos un run con `secretos`/`sast`/`sca` en rojo y uno con `iac`/`dast` en rojo). Sus URLs están en `security/politica-de-bloqueo.md`.
  - G1-AC3 `grep -nE '\|\| *true|continue-on-error|exit-code 0' .github/workflows/devsecops.yml` no devuelve nada.
  - G1-AC4 `permissions: contents: read` está a nivel superior y ningún job declara `permissions`.
  - G1-AC5 Todo `uses:` tiene la forma `owner/repo@<40 hex> # vX.Y.Z`, y toda imagen de herramienta lleva `@sha256:<64 hex>`. Los valores coinciden con `gh api` y `docker buildx imagetools inspect` en el momento del PR.
  - G1-AC6 `[E2E]` Los artefactos del run en verde contienen:
    - `gitleaks.json`;
    - `semgrep.sarif`, SARIF 2.1.0 válido;
    - `sbom.cdx.json`, con `bomFormat: CycloneDX`, sin `cypress` y sin componentes que vengan de `security/`;
    - `grype.json`;
    - el reporte de Checkov;
    - `trivy-image.json`;
    - `zap-baseline.{html,json,xml}`;
    - los reportes `zap-auth.*`.
  - G1-AC7 `[E2E]` El log de `dast` muestra que la prueba de humo de login terminó en `/dashboard` y que la comprobación de autenticación de ZAP encontró `/profile`. Además, en local, con una contraseña incorrecta en el plan, esa comprobación falla (el PR lo documenta).
  - G1-AC8 `[E2E]` Sin secretos configurados, `publicacion` termina en verde y su resumen dice que se omitió la publicación a DT y a DD.
  - G1-AC9 `semgrep --test .semgrep/` pasa. El SARIF completo del run "antes" contiene `nodegoat-eval-request` en `contributions.js:32-34`, `nodegoat-mongo-where-interpolation` en `allocations-dao.js:78` y `nodegoat-open-redirect-request` en `index.js:72`.
  - G1-AC10 Cada entrada de `.gitleaksignore`, `.grype.yaml`, `.checkov.yaml` y `.trivyignore.yaml`, y cada WARN o IGNORE de `rules.tsv`, tiene justificación y destino (grupo o excepción). Cada una corresponde a un hallazgo presente en los reportes de `security/reportes/antes/`.
  - G1-AC11 `security/vex/nodegoat.openvex.json` es OpenVEX válido y la purl de `swig` coincide con la del SBOM. `grype.json` muestra la vulnerabilidad de swig suprimida por VEX.
  - G1-AC12 No existen `.github/workflows/e2e-test.yml` ni `lint.yml`, ni ningún otro workflow que corra en PR.
  - G1-AC13 `docker compose -f infra/docker-compose.yml config` es válido. En local, con `EXTRA_CA_BUNDLE` y `HOST_PORT=4100`, la app levanta y pasa FM-01.
  - G1-AC14 El README nombra a los integrantes con sus carnés y tiene la sección "Uso de IA". Ningún enlace del README apunta a un archivo inexistente.
  - G1-AC15 `security/politica-de-bloqueo.md` tiene una fila por cada gate (secretos, SAST, SCA-vulnerabilidades, SCA-licencias, IaC, imagen, DAST) con las columnas "bloquea / avisa / línea base / excepción".
  - G1-AC16 La imagen construida en G1 no contiene la CA: `docker history --no-trunc` no muestra `.local/` ni el contenido del bundle.

### G2 — Diseño: arquitectura, DFD con límites de confianza, clasificación de datos y 10+ requisitos ASVS  (depende de: —; puede ir en paralelo con G1)
- **Tareas:**
  1. **Generador del modelo.** Copiar de `Esaban17/eventosu-threat-model/tools/` (clonado en el scratchpad) `dfd.py`, `render.py`, `data.py` y `generar.sh`, y adaptarlos a NodeGoat en `security/threat-model/tools/`. Hay que quitar el árbol de ataque y la dependencia de graphviz, y deben correr en Python 3.9.
  2. **DFD** de nivel 0 (contexto) y nivel 1 en el modelo de Threat Dragon v2 `security/threat-model/nodegoat.json`, con el mismo formato y versión que `eventosu.json`. Elementos:
     - **Actores:** Empleado (usuario), Administrador, Sitio externo (research/needle) y Khan Academy (`/learn`).
     - **Procesos (Express):** sesión y autenticación, módulos de negocio, research proxy y motor Swig.
     - **Almacenes:** MongoDB (colecciones `users`, `allocations`, `contributions`, `memos`, `counters`) y la MemoryStore de sesiones.
     - **Límites de confianza:**
       - Internet ↔ contenedor web;
       - contenedor web ↔ contenedor mongo (red Docker);
       - contenedor web ↔ Internet saliente.
     - **Flujos:** cada uno con su protocolo y su dato.
  3. Generar los SVG del DFD y de la arquitectura en `security/diseño/img/`.
  4. **`security/diseño/diseño.md`**, con estas secciones:
     - **Arquitectura:** componentes, despliegue con compose, puertos e imagen.
     - **DFD** y explicación de cada límite de confianza.
     - **Clasificación de datos**, con niveles Restringido, Confidencial, Interno y Público:
       - credenciales (contraseñas en texto plano: `user-dao.js:25`);
       - PII y datos financieros del perfil (`ssn`, `dob`, `bankAcc`, `bankRouting`: `profile-dao.js:42-61`);
       - contribuciones y allocations;
       - memos;
       - ID de sesión.
     - **Tabla de 12 o más requisitos ASVS 4.0.3**, nivel 1 o 2. El ID y el texto se toman exactos del PDF de clase `OWASP_Application_Security_Verification_Standard_4.0.3-es__5_.pdf`. Cada fila indica el estado en NodeGoat y el control del pipeline que lo verifica. Candidatos:
       - V2.4.1 (almacenamiento de contraseñas)
       - V2.2.1 (anti-automatización)
       - V3.2.1 (regenerar la sesión)
       - V3.4.2 / V3.4.3 (HttpOnly / SameSite)
       - V4.2.1 (IDOR)
       - V4.1.3 / V4.1.5 (mínimo privilegio / fallo seguro del control de acceso)
       - V4.2.2 (CSRF)
       - V5.2.4 (sin eval)
       - V5.3.4 (inyección en la base de datos)
       - V5.1.5 (redirecciones)
       - V12.6.1 (SSRF)
       - V14.2.1 (componentes)
       - V14.3.3 (cabeceras que revelan versión)
       - V14.4.4 / V14.4.7 (nosniff / frame)
       - V2.10.4 / V6.4.1 (secretos)
       - V7.1.1 (logs sin credenciales)
- **Archivos:** `security/diseño/diseño.md`, `security/diseño/img/*.svg`, `security/threat-model/nodegoat.json`, `security/threat-model/tools/*`.
- **Complejidad:** normal
- **Riesgo:** —
- **Criterios de aceptación:**
  - G2-AC1 `bash security/threat-model/tools/generar.sh` regenera `nodegoat.json` y los SVG con Python 3.9 sin errores, y `git diff --exit-code` sale limpio.
  - G2-AC2 `nodegoat.json` tiene `version` y la estructura `summary`/`detail.diagrams[].cells` igual que `eventosu.json`, 2 diagramas y 3 o más celdas `trust-boundary-box`.
  - G2-AC3 `diseño.md` tiene las secciones Arquitectura, DFD, Clasificación de datos y Requisitos ASVS. La tabla ASVS tiene 10 o más filas, cada una con un ID V*.*.* que existe en el PDF de ASVS 4.0.3 de clase.
  - G2-AC4 Toda PII y toda credencial citada lleva un archivo:línea real.
  - G2-AC5 Después del merge, `gh api repos/Esaban17/NodeGoat/contents/security` lista `diseño` con la ñ correcta.

### G3 — Modelo de amenazas STRIDE (12+) y matriz de trazabilidad  (depende de: G2)
- **Tareas:**
  1. Añadir a `tools/data.py` 12 o más amenazas, con al menos una por categoría STRIDE.
     - Cada amenaza va sobre un elemento o flujo del DFD e incluye: componente, escenario, impacto, probabilidad, prioridad (matriz 3×3, como en la referencia), mitigación, requisito ASVS de G2 y control. El control puede ser SAST, SCA, IaC, DAST, revisión manual o pentest.
     - Base real, por categoría:
       - **S (suplantación):** sesión sin regenerar (`session.js:116`); open redirect usado para phishing (`index.js:72`).
       - **T (manipulación):** `eval` (`contributions.js:32`); `$where` (`allocations-dao.js:78`); XSS almacenado en memos (`server.js:137`, `memos.html:31`); CSRF (`server.js:104-113`).
       - **R (repudio):** sin auditoría de cambios de perfil ni de logins; log injection (`session.js:64`).
       - **I (divulgación de información):** IDOR (`allocations.js:16-18`); enumeración de usuarios (`session.js:60-61`); contraseñas en claro (`user-dao.js:25`); SSRF (`research.js:15`); secretos en el repo (`config/env/all.js:8`).
       - **D (denegación de servicio):** `while(true)` vía `$where` o `eval`.
       - **E (elevación de privilegios):** `/benefits` sin `isAdmin` (`index.js:55-56`); contenedor con npm y base EOL.
  2. Regenerar el JSON. Las amenazas van en `data.threats` de cada celda.
  3. Escribir `security/threat-model/amenazas.md` con la tabla de amenazas y la matriz amenaza → ASVS → control del pipeline → estado. El estado es uno de: corregida en G#, línea base o pentest.
- **Archivos:** `security/threat-model/tools/data.py`, `security/threat-model/nodegoat.json`, `security/threat-model/amenazas.md`.
- **Complejidad:** normal
- **Riesgo:** —
- **Criterios de aceptación:**
  - G3-AC1 `nodegoat.json` tiene 12 o más amenazas, con las 6 categorías STRIDE (S, T, R, I, D, E) presentes. Se comprueba con `python3 -c` sobre el JSON.
  - G3-AC2 Toda amenaza tiene `mitigation` no vacío y `severity`.
  - G3-AC3 Cada fila de `amenazas.md` tiene un requisito ASVS que existe en la tabla de G2, y un control del pipeline o "revisión manual/pentest".
  - G3-AC4 Cada hallazgo H1–H8 está trazado al menos a una amenaza. Las amenazas que se corrigen en G4–G12 apuntan a su grupo.
  - G3-AC5 Cada amenaza tiene la misma estructura que en `eventosu.json`: `id`, `title`, `type`, `modelType: STRIDE`, `status`, `severity`, `description` y `mitigation`.

### G4 — Endurecer `infra/Dockerfile` y `infra/docker-compose.yml` (H1, IaC)  (depende de: G1)
- **Tareas:**
  1. **Dockerfile**, según el ADR `imagen-base-node22-alpine`:
     - las dos etapas sobre `node:22-alpine@sha256:<real>`;
     - `npm ci --omit=dev --ignore-scripts` con la CA opcional;
     - borrar `npm`, `npx`, `corepack` y `yarn` del runtime;
     - código y `node_modules` propiedad de root, de solo lectura;
     - `USER node`, `HEALTHCHECK` y `CMD ["node","server.js"]`;
     - ampliar `.dockerignore` con `.git`, `.github`, `security`, `docs`, `test`, `infra`, `reportes`, `.semgrep`, `.zap`, `node_modules` y `*.md`.
  2. **Compose:**
     - `mongo:4.4@sha256:<real>`;
     - el `command` del web usa `node server.js` en lugar de `npm start`;
     - en el web: `security_opt: [no-new-privileges:true]`, `cap_drop: [ALL]`, `read_only: true` y `tmpfs: [/tmp]`.
  3. Quitar de `.checkov.yaml` las entradas resueltas y vaciar `.trivyignore.yaml`. Lo que no se pueda resolver queda solo como excepción justificada.
  4. Hacer la comprobación diferencial contra `nodegoat-base`.
  5. Crear `docs/feature-map.md` con FM-01 a FM-09.
  6. Si se activa el respaldo con node:12, actualizar el ADR y la política.
- **Archivos:** `infra/Dockerfile`, `infra/docker-compose.yml`, `.dockerignore`, `.checkov.yaml`, `.trivyignore.yaml`, `docs/feature-map.md`. Si aplica el respaldo, también `docs/decisions/2026-12-02-imagen-base-node22-alpine.md` y `security/politica-de-bloqueo.md`.
- **Complejidad:** alta (implementer-opus)
- **Riesgo:** ⚠ parada (IaC/infraestructura). Aprobado para auto-merge con el CI en verde.
- **Criterios de aceptación:**
  - G4-AC1 `[E2E]` `iac` en verde, con `.trivyignore.yaml` vacío (o solo con excepciones justificadas) y sin `skip-check` de deuda asignada a G4.
  - G4-AC2 `[E2E]` `dast` en verde: la prueba de humo de login termina en `/dashboard`.
  - G4-AC3 `docker run --rm --entrypoint sh nodegoat:local -c 'id -u; command -v npm || echo no-npm'` imprime un uid distinto de 0 y `no-npm`.
  - G4-AC4 La imagen tiene `Healthcheck` y `docker compose ps` muestra el servicio `healthy`.
  - G4-AC5 `[E2E]` E2E local en el puerto 4100 con la CA pasada por `--secret`: pasan FM-01, FM-02 y FM-09, y la tabla diferencial coincide salvo en las diferencias aprobadas.
  - G4-AC6 `docker history --no-trunc` no contiene la CA ni `.local/`, y la imagen no contiene `/run/secrets/extra_ca`.
  - G4-AC7 El PR enlaza los reportes "antes" de Checkov y Trivy (`security/reportes/antes/`) y los "después" (artefactos del run).
  - G4-AC8 `docker compose config` muestra el puerto publicado solo en `127.0.0.1`.

### G5 — Corregir la SSJS injection por `eval` en contribuciones (H2, SAST)  (depende de: G1)
- **Tareas:**
  1. Crear `app/security/validate.js` con `toPercent`.
  2. En `contributions.js:32-34`, reemplazar `eval` por `toPercent` y quitar el comentario `/*jslint evil: true */`.
  3. Crear `test/security/validate.prop.test.js` con la propiedad I1.
  4. Añadir el step de propiedades al job `sast`. La versión de fast-check se fija exacta, tomada de `npm view fast-check version`.
- **Archivos:** `app/security/validate.js`, `app/routes/contributions.js`, `test/security/validate.prop.test.js`, `.github/workflows/devsecops.yml`.
- **Complejidad:** normal
- **Riesgo:** —
- **Criterios de aceptación:**
  - G5-AC1 `[E2E]` `sast` en verde, y su log muestra que la propiedad I1 se ejecuta y pasa.
  - G5-AC2 `[E2E]` El SARIF del PR no tiene hallazgos de eval en `app/routes/contributions.js` (ni de la regla propia ni de `p/default`), y el del "antes" sí. El PR cita ambos conteos.
  - G5-AC3 `[E2E]` E2E local: FM-03 guarda los valores, FM-04 muestra el error, y justo después FM-01 sigue pasando.
  - G5-AC4 `grep -n "eval(" app/routes/contributions.js` no devuelve nada.

### G6 — Quitar los secretos embebidos (H3, Secretos)  (depende de: G1)
- **Tareas:**
  1. `git rm -r artifacts/cert/`. Los únicos usos están en código comentado (`server.js:18-28` y `:149-155`), que se deja como está.
  2. En `config/env/all.js:8-9`: leer `COOKIE_SECRET` y `CRYPTO_KEY` del entorno, con fallback `crypto.randomBytes(32).toString("hex")`.
  3. En `config/env/development.js:6` y `config/env/test.js:6`: `zapApiKey: process.env.ZAP_API_KEY || ""`.
  4. Vaciar `.gitleaksignore`.
  5. En la política, documentar que la llave sigue en el historial. Se acepta porque es un certificado autofirmado vencido el 2016-04-24 y sin uso. La historia no se reescribe (ADR de gates).
- **Archivos:** `artifacts/cert/server.key` y `server.crt` (borrar), `config/env/all.js`, `config/env/development.js`, `config/env/test.js`, `.gitleaksignore`, `security/politica-de-bloqueo.md` (solo el párrafo de secretos).
- **Complejidad:** normal
- **Riesgo:** ⚠ parada (secretos). Aprobado para auto-merge con el CI en verde. No crea ni rota secretos reales.
- **Criterios de aceptación:**
  - G6-AC1 `[E2E]` `secretos` en verde con `.gitleaksignore` sin entradas activas. `.gitleaks.toml` no cambia.
  - G6-AC2 `[E2E]` El `gitleaks.json` del run "antes" contiene `artifacts/cert/server.key` (y `zapApiKey`, si lo reportó); el del PR no contiene ninguno.
  - G6-AC3 `grep -rnE "session_cookie_secret_key_here|a_secure_key_for_crypto_here|v9dn0balpqas1pcc281tn5ood1" config/` no devuelve nada.
  - G6-AC4 `[E2E]` E2E local: FM-01 y FM-09 pasan sin definir `COOKIE_SECRET`.

### G7 — Quitar la dependencia `forever`, que no se usa (H4, SCA)  (depende de: G1)
- **Tareas:**
  1. Confirmar que no se usa: `grep -rn "forever" --exclude-dir=node_modules .` solo debe mostrar `package.json`, el lockfile y el `Procfile`.
  2. `npm uninstall forever`, con `NODE_EXTRA_CA_CERTS` apuntando a la CA.
  3. Cambiar el `Procfile` a `web: node server.js`.
  4. Quitar de `.grype.yaml` las entradas de la cadena.
  5. Refrescar `security/sbom/nodegoat.cdx.json` con el artefacto del PR.
- **Archivos:** `package.json`, `package-lock.json`, `Procfile`, `.grype.yaml`, `security/sbom/nodegoat.cdx.json`.
- **Complejidad:** normal
- **Riesgo:** —
- **Criterios de aceptación:**
  - G7-AC1 `[E2E]` `sca` en verde sin las entradas de la cadena de `forever`.
  - G7-AC2 `[E2E]` El SBOM del PR no contiene `forever`, `flatiron`, `nconf`, `optimist` ni `broadway`, y el número de CRITICAL en `grype.json` baja respecto del "antes". El PR cita los dos números. *Enmienda (2026-12-02):* se exceptúan `optimist@0.6.1` y `minimist@0.0.10`, que no llegan por `forever` sino por `swig@1.4.2` (dependencia de runtime) y siguen en el SBOM; GHSA-xvch-5gv4-984h en `minimist@0.0.10` queda como excepción en `.grype.yaml` (ADR [minimist-via-swig-excepcion](../../decisions/2026-12-02-minimist-via-swig-excepcion.md)).
  - G7-AC3 `[E2E]` E2E local: FM-01 pasa con la imagen reconstruida.
  - G7-AC4 El diff del lockfile solo elimina paquetes; no sube la versión de ningún otro.

### G8 — Cabeceras de seguridad y cookie SameSite (H5, DAST)  (depende de: G1)
- **Tareas:**
  1. En `server.js`:
     - `app.disable("x-powered-by")`;
     - un middleware de 4 líneas con `X-Content-Type-Options: nosniff` y `X-Frame-Options: DENY`, registrado antes de `express.static`;
     - la cookie de sesión con `cookie: { httpOnly: true, sameSite: "lax" }` (express-session 1.15.6; verificar que aparece en el `Set-Cookie`).
  2. En `.zap/rules.tsv`, pasar a FAIL los IDs confirmados en la calibración.
  3. No usar helmet: la versión instalada es vulnerable. La CSP queda en WARN como excepción, porque las vistas tienen scripts inline.
- **Archivos:** `server.js`, `.zap/rules.tsv`.
- **Complejidad:** normal
- **Riesgo:** —
- **Criterios de aceptación:**
  - G8-AC1 `[E2E]` `dast` en verde con esas reglas en FAIL.
  - G8-AC2 `[E2E]` El `zap-baseline.json` del run "antes" contiene esas alertas; el del PR no.
  - G8-AC3 `[E2E]` E2E local: FM-07 (`curl -sI http://localhost:4100/login`) y FM-01 pasan.

### G9 — Madurez SAMM (actual y objetivo) y plan de pentest  (depende de: G3)
- **Tareas:**
  1. **`security/madurez.md`**: tabla con las 15 prácticas de OWASP SAMM 2.0.
     - Para cada práctica, el nivel actual (0–3) del fork al empezar (`c5cb68a`: sin pipeline ni documentación de seguridad) y el nivel objetivo, con evidencia y justificación.
     - Cada nivel cita la pregunta que lo sustenta en la hoja `Interview` de `SAMM_spreadsheet-1.xlsx` (carpeta de clase; se lee con openpyxl).
     - La columna "Después" se llena en G14.
  2. **`security/pentest-plan.md`**:
     - Alcance: solo el contenedor propio en localhost. Fuera de alcance: terceros, DT y DD.
     - Reglas de enfrentamiento.
     - Metodología: OWASP WSTG.
     - 10 o más casos priorizados por las amenazas de G3. Cada caso lleva su ID WSTG (por ejemplo, WSTG-INPV-05 para `$where` o WSTG-ATHZ-04 para IDOR), la amenaza `AM-xx`, la prioridad y el criterio de éxito.
     - Cronograma.
     - Formato del reporte.
- **Archivos:** `security/madurez.md`, `security/pentest-plan.md`.
- **Complejidad:** normal
- **Riesgo:** —
- **Criterios de aceptación:**
  - G9-AC1 Las 15 prácticas tienen nivel actual, nivel objetivo y evidencia (archivo, PR o "no existe").
  - G9-AC2 El plan tiene las 6 secciones y 10 o más casos, cada uno con su `AM-xx` y su ID WSTG.
  - G9-AC3 El alcance prohíbe objetivos distintos de `localhost` y `127.0.0.1`.

### G10 — Corregir la inyección `$where` en allocations (H6, SAST)  (depende de: G5)
- **Tareas:**
  1. Añadir `toThreshold` a `app/security/validate.js`.
  2. En `allocations-dao.js:57-85`:
     - si el umbral no es válido, devolver `callback("Invalid threshold")`;
     - si es válido, consultar `{userId: parsedUserId, stocks: {$gt: n}}`.
  3. Añadir la propiedad I2 al test.
  4. Opcional: `type="number"` en `allocations.html:21-22`.
- **Archivos:** `app/security/validate.js`, `app/data/allocations-dao.js`, `test/security/validate.prop.test.js` (opcional: `app/views/allocations.html`).
- **Complejidad:** normal
- **Riesgo:** —
- **Criterios de aceptación:**
  - G10-AC1 `[E2E]` `sast` en verde con I2. El SARIF del PR no tiene `nodegoat-mongo-where-interpolation`; el del "antes" sí.
  - G10-AC2 `[E2E]` E2E local: FM-05 pasa.
  - G10-AC3 `grep -n '\$where' app/data/allocations-dao.js` solo encuentra líneas comentadas.

### G11 — Corregir el open redirect en `/learn` (H7, SAST)  (depende de: G10)
- **Tareas:**
  1. Añadir `safeRedirect` y `ALLOWED_REDIRECTS` a `app/security/validate.js`. La lista tiene una sola URL: la de `layout.html:62`.
  2. Usar `safeRedirect` en `index.js:70-73`.
  3. Añadir la propiedad I3 al test.
- **Archivos:** `app/security/validate.js`, `app/routes/index.js`, `test/security/validate.prop.test.js`.
- **Complejidad:** normal
- **Riesgo:** —
- **Criterios de aceptación:**
  - G11-AC1 `[E2E]` `sast` en verde con I3. El SARIF del PR no tiene hallazgos de open redirect en `index.js`; el del "antes" sí.
  - G11-AC2 `[E2E]` E2E local: FM-06 pasa.

### G12 — Actualizar dependencias de runtime dentro de semver, incluida `marked` (H8, SCA)  (depende de: G7)
- **Tareas:**
  1. Ejecutar `npm audit fix --omit=dev` (nunca `--force`) con la CA.
  2. Revisar el diff: solo debe tocar dependencias de runtime, y `marked` debe quedar en 0.3.x.
  3. Si `bson` sigue bloqueando, evaluar `overrides: {"bson": "1.1.x"}` y validarlo con FM-01 y FM-08. Si falla, dejarlo como excepción con el plan "migrar el driver".
  4. Quitar de `.grype.yaml` las entradas resueltas.
  5. Refrescar el SBOM versionado.
- **Archivos:** `package.json`, `package-lock.json`, `.grype.yaml`, `security/sbom/nodegoat.cdx.json`.
- **Complejidad:** normal
- **Riesgo:** — (si rompe la app, el grupo se descarta: es margen)
- **Criterios de aceptación:**
  - G12-AC1 `[E2E]` `sca` y `dast` en verde.
  - G12-AC2 `[E2E]` En `grype.json` no quedan CRITICAL con corrección sin ignorar, salvo excepciones justificadas. El PR cita los conteos de antes y después.
  - G12-AC3 `[E2E]` E2E local: FM-01, FM-03, FM-08 y FM-09 pasan.
  - G12-AC4 Ninguna dependencia de `package.json` cambia de versión mayor.

### G13 — Playbook de Ansible para desplegar y endurecer el host (IaC adicional)  (depende de: G4)
- **Tareas:**
  1. Escribir `infra/ansible/site.yml` para un host Ubuntu:
     - Docker Engine desde el repo oficial (`get_url` con `checksum` o clave GPG);
     - copiar `infra/docker-compose.yml`;
     - SSH con `PermitRootLogin no` y `PasswordAuthentication no`;
     - UFW con deny por defecto, y el puerto 22 abierto solo para `{{ admin_cidr }}`;
     - `no_log: true` en las tareas que usan Vault (`vault_cookie_secret`, solo referenciado, sin valor en el repo).
  2. Escribir `infra/ansible/inventory.example.ini` con la IP de documentación 192.0.2.10.
  3. Corregir lo que reporte Checkov.
- **Archivos:** `infra/ansible/site.yml`, `infra/ansible/inventory.example.ini`.
- **Complejidad:** normal
- **Riesgo:** ⚠ parada (IaC). Solo se escribe y se escanea; nunca se ejecuta `ansible-playbook`. Aprobado para auto-merge.
- **Criterios de aceptación:**
  - G13-AC1 `[E2E]` `iac` en verde, y el reporte de Checkov lista checks del framework `ansible` sobre `site.yml`.
  - G13-AC2 `secretos` en verde y sin IPs reales en los archivos.
  - G13-AC3 `ansible-playbook --syntax-check -i inventory.example.ini site.yml` pasa dentro de una imagen de ansible-core fijada por digest. Solo valida la sintaxis; no ejecuta nada.

### G14 — Resultados, remediación, reportes "después", madurez final, README completo y escaneo local  (depende de: G4, G5, G6, G7, G8; idealmente también G10, G11, G12 y G13)
- **Tareas:**
  1. **Reportes "después".**
     - Descargar a `security/reportes/despues/` los artefactos del último run en verde de un PR basado en el HEAD actual de `main` (este mismo PR los genera).
     - Escaneo DAST completo local contra `http://localhost:4100` (`zap-full-scan.py` o el plan AF con `activeScan`), guardado en `security/reportes/despues/zap-full.html`.
     - Prohibido escanear cualquier otro host. Anotar si el escaneo activo tumbó la app.
  2. **`security/resultados.md`:**
     - conteos de antes y después por herramienta, con run y SHA;
     - top 5 de SAST: verdadero o falso positivo, causa y archivo:línea;
     - top 5 de DAST: alerta, evidencia y verdadero o falso positivo;
     - tabla de priorización SCA: CVE/GHSA, paquete, CVSS, EPSS (`https://api.first.org/data/v1/epss?cve=`), CISA KEV (JSON oficial), alcanzabilidad y decisión;
     - API scan: "no aplica".
  3. **`security/remediacion.md`:** H1–H8, cada uno con su PR, los runs de antes y después y el diff de la línea base. Al final, las excepciones vigentes, incluido el VEX de swig.
  4. Llenar la columna "Después" de `madurez.md`, con evidencia.
  5. Escribir `security/scripts/escanear-local.sh`.
  6. **README completo:**
     - cómo levantar la app desde `infra/`;
     - cómo correr cada etapa en local;
     - proxy corporativo (`EXTRA_CA_BUNDLE`, BuildKit `--secret`; nunca desactivar TLS);
     - publicación a DT y DD (`gh run download` + `publicar.sh`);
     - variables de entorno;
     - mapa de `security/`.
  7. Refrescar el SBOM final.
- **Archivos:** `security/resultados.md`, `security/remediacion.md`, `security/madurez.md` (columna Después), `security/reportes/despues/*`, `security/sbom/nodegoat.cdx.json`, `security/scripts/escanear-local.sh`, `README.md`.
- **Complejidad:** normal
- **Riesgo:** —
- **Criterios de aceptación:**
  - G14-AC1 Cada número que aparece en `resultados.md` y `remediacion.md` se puede trazar a `security/reportes/` o a la URL de un run citado.
  - G14-AC2 `remediacion.md` lista 5 o más correcciones mergeadas, cada una con su PR en `Esaban17/NodeGoat` y dos runs.
  - G14-AC3 La tabla de priorización tiene CVSS, EPSS, KEV y alcanzabilidad para cada CRITICAL y HIGH de runtime, tanto los que siguen vivos como los corregidos, con la fecha de consulta de EPSS y KEV.
  - G14-AC4 `bash security/scripts/escanear-local.sh secretos` funciona con `EXTRA_CA_BUNDLE` y da el mismo veredicto que el CI. El guard de ZAP rechaza cualquier host distinto de `localhost` y `127.0.0.1`.
  - G14-AC5 `grep -rnE "strict-ssl|NODE_TLS_REJECT_UNAUTHORIZED|--insecure| -k " README.md security/scripts/` no devuelve nada.
  - G14-AC6 Ningún enlace relativo del README apunta a un archivo inexistente.

### G15 — Documento técnico PDF (15–25 páginas, 9 secciones)  (depende de: G2, G3, G9, G14)
- **Tareas:**
  1. Escribir `security/informe/01-portada-resumen.md`: portada, integrantes y resumen ejecutivo de una página.
  2. Escribir `security/informe/09-cierre.md`: madurez antes y después, lecciones aprendidas y próximos pasos.
  3. Crear `security/informe/estilo.css`, basado en el CSS del `build_report.py` de referencia, en tamaño carta.
  4. Crear `security/informe/pendientes.lua`: si falta una imagen, muestra un recuadro "PENDIENTE: captura <ruta>".
  5. Escribir `security/scripts/generar-pdf.sh`: pandoc → Chrome headless → `pdfinfo` (15–25 páginas). Concatena en este orden:
     1. `informe/01-portada-resumen.md`
     2. `madurez.md`
     3. `diseño/diseño.md`
     4. `threat-model/amenazas.md`
     5. `pipeline.md` + `politica-de-bloqueo.md`
     6. `resultados.md`
     7. `remediacion.md`
     8. `pentest-plan.md`
     9. `informe/09-cierre.md`

     Las capturas se toman de `security/capturas/*.png`.
  6. Generar y versionar `security/informe/informe.pdf`.
- **Archivos:** `security/informe/{01-portada-resumen.md,09-cierre.md,estilo.css,pendientes.lua,informe.pdf}`, `security/scripts/generar-pdf.sh`.
- **Complejidad:** normal
- **Riesgo:** —
- **Criterios de aceptación:**
  - G15-AC1 El script termina con código 0 y `pdfinfo` reporta entre 15 y 25 páginas.
  - G15-AC2 `pdftotext` muestra los 9 títulos de sección del enunciado, en orden.
  - G15-AC3 Las capturas que faltan se ven como recuadros "PENDIENTE"; al agregarlas y regenerar, los recuadros desaparecen.
  - G15-AC4 El PDF incluye los DFD en SVG, legibles, y la tabla ASVS.

### G16 — PRs de evidencia de que los gates bloquean (no se mergean)  (depende de: G4, G8 y P7)
- **Tareas:**
  1. **PR-E1** `evidencia/gates-codigo` (no se mergea). Introduce tres hallazgos a propósito:
     - `eval(req.query.x)` en una ruta nueva → debe bloquear `sast`.
     - Una llave RSA desechable recién generada con `openssl genrsa 2048`, que no se usa en ningún lado → debe bloquear `secretos`. Si la push protection de GitHub rechaza el push, esa captura sirve de evidencia y se usa otro patrón que gitleaks detecte.
     - `lodash@4.17.4` → debe bloquear `sca`.
  2. **PR-E2** `evidencia/gates-runtime` (no se mergea):
     - `USER root` al final de `infra/Dockerfile` → debe bloquear `iac`.
     - Quitar `app.disable("x-powered-by")` → debe bloquear `dast`.
  3. Agregar los enlaces a PR-E1, PR-E2 y sus runs en rojo en `security/politica-de-bloqueo.md` y `remediacion.md`, mediante un PR de documentación. Ese PR necesita la aprobación del otro integrante, por P7 (ver Q2).
- **Archivos:** solo los branches de evidencia. En `main` solo cambian los enlaces de `security/politica-de-bloqueo.md` y `security/remediacion.md`.
- **Complejidad:** normal
- **Riesgo:** — (los PRs no se mergean; la llave es desechable y no se usa)
- **Criterios de aceptación:**
  - G16-AC1 `[E2E]` En PR-E1, `secretos`, `sast` y `sca` quedan en rojo, y el log de cada uno identifica el hallazgo introducido.
  - G16-AC2 `[E2E]` En PR-E2, `iac` y `dast` quedan en rojo por esos dos cambios.
  - G16-AC3 `[E2E]` Con P7 activa, el PR muestra "Merging is blocked" (captura P8).

## Matriz enunciado → grupo

| Requisito del enunciado (fase / estructura / rúbrica) | Cubierto en |
|---|---|
| Fase 0: SAMM, nivel actual y objetivo | G9 (`security/madurez.md`) |
| Fase 1: arquitectura y despliegue | G2 (`security/diseño/diseño.md`) |
| Fase 1: DFD con límites de confianza | G2 (`nodegoat.json`, SVG) |
| Fase 1: clasificación de datos | G2 |
| Fase 1: 10+ requisitos ASVS | G2 |
| Fase 2: STRIDE en Threat Dragon, 12+ amenazas, una por categoría | G3 |
| Fase 2: impacto, probabilidad, prioridad y mitigación | G3 |
| Fase 2: mitigación → ASVS → control; JSON + tabla + matriz | G3 |
| Fase 3: Semgrep con SARIF | G1 (`sast`) |
| Fase 3: extensión en el IDE (captura) | P10 |
| Fase 3: análisis de los 5 hallazgos SAST más relevantes | G14 |
| Fase 4: SBOM CycloneDX con Syft en cada build | G1 (`sca`) + `security/sbom/` |
| Fase 4: Grype con umbral | G1 |
| Fase 4: SBOM en Dependency-Track + al menos una política | G1 (`publicar.sh`) + P3/P4 |
| Fase 4: Dependabot | G1 + P5 |
| Fase 4: priorización CVSS/EPSS/KEV/alcanzabilidad | G14 |
| Fase 4: al menos un VEX | G1 |
| Fase 5: Dockerfile endurecido | G4 |
| Fase 5: infraestructura de despliegue (compose/Ansible) | G1, G4, G13 |
| Fase 5: Checkov sobre IaC + Trivy sobre imagen | G1 (`iac`) |
| Fase 5: antes y después | G1 (antes) + G4 + G14 |
| Fase 6: ZAP baseline en cada PR con `rules.tsv` | G1 (`dast`) |
| Fase 6: ZAP full local | G14 |
| Fase 6: API scan | "no aplica" (G14) |
| Fase 6: escaneo autenticado | G1 (`.zap/plan.yaml`) |
| Fase 6: análisis de los 5 hallazgos DAST | G14 |
| Fase 7: protección de rama, revisión obligatoria y checks requeridos | P7 + G16 |
| Fase 7: política de bloqueo por herramienta | G1 |
| Fase 7: DefectDojo | G1 (`publicar.sh`) + P3/P6 |
| Fase 7: 5+ hallazgos corregidos con PR de antes y después | G4–G8 (+G10–G12 de margen) + G14 |
| Fase 8: plan de pentest basado en el modelo de amenazas | G9 |
| Fase 8: madurez final y comparación | G14 + G15 |
| Pipeline: 7 etapas en orden en cada PR a `main` | G1 |
| Pipeline: umbral documentado que falla de verdad | G1 + G16 |
| Pipeline: `contents: read` | G1 (AC4) |
| Pipeline: acciones fijadas por SHA (extra) | G1 (AC5) |
| Pipeline: checks obligatorios en `main` | P7 |
| Estructura: `.github/workflows/devsecops.yml` | G1 |
| Estructura: `.semgrep/` | G1 |
| Estructura: `.zap/rules.tsv` y `.zap/plan.yaml` | G1 |
| Estructura: `infra/` | G1, G4, G13 |
| Estructura: `security/diseño/` | G2 |
| Estructura: `security/threat-model/` | G2, G3 |
| Estructura: `security/sbom/` y `security/vex/` | G1 |
| Estructura: `security/politica-de-bloqueo.md` | G1 |
| Estructura: `security/pentest-plan.md` | G9 |
| Estructura: `README.md` | G1, G14 |
| PDF: 9 secciones, 15–25 páginas | G15 |
| Ética: solo contenedores propios, sin secretos, IA declarada | G1, G6, G14 |
| Rúbrica: Diseño (3) | G2 |
| Rúbrica: Amenazas (3) | G3 |
| Rúbrica: Pipeline (6) | G1 |
| Rúbrica: Guardrails (2) | G1 + P7 + G16 |
| Rúbrica: Remediación (2) | G4–G8 + VEX (G1) + P6 |
| Rúbrica: Pentest y madurez (2) | G9 + G14 |
| Rúbrica: Defensa (2) | P11 |
| Extra: DAST autenticado | G1 |
| Extra: reglas SAST propias | G1 |

## Pendientes manuales del usuario (comandos exactos)

> Ningún agente ejecuta estos pasos (ADR `paradas-aprobadas-y-acciones-manuales`).

**P1 — Habilitar Actions y dejar el token en solo lectura** (antes de G1).

```bash
gh api -X PUT repos/Esaban17/NodeGoat/actions/permissions -F enabled=true -f allowed_actions=all
gh api -X PUT repos/Esaban17/NodeGoat/actions/permissions/workflow -f default_workflow_permissions=read -F can_approve_pull_request_reviews=false
```

Después, abrir `https://github.com/Esaban17/NodeGoat/actions`. Si aparece el aviso del fork, pulsar **"I understand my workflows, go ahead and enable them"**.

**P2 — CA local en cada terminal de trabajo.**

```bash
export EXTRA_CA_BUNDLE="/Users/esaban/Desktop/Universidad/UNIVERSIDAD GALILEO/Ciberseguridad/proyecto-cyber/.local/ca-bundle.pem"
```

**P3 — DT y DefectDojo locales, y publicación desde un run real.**

1. Levantar DefectDojo desde su carpeta de clase con `docker compose -p django-defectdojo up -d`. Obtener el token en `http://localhost:8090` → menú de usuario → API v2 Key.
2. Comprobar la API de Dependency-Track con `curl -s http://127.0.0.1:8081/api/version`. Si no devuelve JSON, ver Q1.
3. Crear la API key de DT en Administration → Access Management → Teams → Automation, con los permisos `BOM_UPLOAD`, `PROJECT_CREATION_UPLOAD` y `VIEW_PORTFOLIO`.
4. Descargar los artefactos del último run en verde y publicarlos:

   ```bash
   # El workflow solo corre en pull_request: se toma el último run de PR en verde
   RUN=$(gh run list --repo Esaban17/NodeGoat --workflow devsecops --event pull_request --status success --limit 1 --json databaseId -q '.[0].databaseId')
   gh run download "$RUN" --repo Esaban17/NodeGoat -D /tmp/nodegoat-reportes
   DT_URL=<url-api> DT_API_KEY=<key> bash security/scripts/publicar.sh dt /tmp/nodegoat-reportes
   DD_URL=http://localhost:8090 DD_TOKEN=<token> bash security/scripts/publicar.sh dd /tmp/nodegoat-reportes
   ```

5. Opcional. Hoy **no** hace falta; solo aplica si algún día las instancias son alcanzables sin exponerlas:

   ```bash
   gh secret set DT_URL --repo Esaban17/NodeGoat
   gh secret set DT_API_KEY --repo Esaban17/NodeGoat
   gh secret set DD_URL --repo Esaban17/NodeGoat
   gh secret set DD_TOKEN --repo Esaban17/NodeGoat
   ```

**P4 — Política en DT y capturas.**

1. En Policy Management → Create Policy, crear "Severidad crítica" con operador ANY, estado de violación FAIL y condición `Severity is CRITICAL`. Asignarla al proyecto `nodegoat`.
2. Guardar las capturas `security/capturas/dt-proyecto.png` y `security/capturas/dt-politica.png`.

**P5 — Dependabot, secret scanning y push protection.**

```bash
gh api -X PUT repos/Esaban17/NodeGoat/vulnerability-alerts
gh api -X PUT repos/Esaban17/NodeGoat/automated-security-fixes
gh api -X PATCH repos/Esaban17/NodeGoat -f 'security_and_analysis[secret_scanning][status]=enabled' -f 'security_and_analysis[secret_scanning_push_protection][status]=enabled'
```

**P6 — Captura de DefectDojo.** Guardar `security/capturas/defectdojo.png`: producto NodeGoat, engagement y findings por herramienta.

**P7 — Protección de rama.** Se activa después del último PR de contenido y antes de G16.

1. Confirmar los nombres reales de los checks desde el último PR en verde:

   ```bash
   SHA=$(gh run list --repo Esaban17/NodeGoat --workflow devsecops --event pull_request --status success --limit 1 --json headSha -q '.[0].headSha')
   gh api repos/Esaban17/NodeGoat/commits/$SHA/check-runs --jq '.check_runs[].name'
   ```

2. Activar la protección. Requiere que Luis André Morales sea colaborador con permiso `push` (ver Q2).

   ```bash
   gh api -X PUT repos/Esaban17/NodeGoat/branches/main/protection --input - <<'EOF'
   {
     "required_status_checks": {"strict": true, "contexts": ["secretos","sast","sca","build","iac","dast"]},
     "enforce_admins": true,
     "required_pull_request_reviews": {"required_approving_review_count": 1, "dismiss_stale_reviews": true},
     "restrictions": null,
     "allow_force_pushes": false,
     "allow_deletions": false
   }
   EOF
   ```

3. Guardar la captura `security/capturas/proteccion-rama.png` (Settings → Branches).

**P8 — Captura del bloqueo.** Guardar `security/capturas/gate-bloqueado.png`: PR-E1 o PR-E2 mostrando "Merging is blocked".

**P9 — Captura de Threat Dragon** (opcional, recomendada). Abrir `security/threat-model/nodegoat.json` en Threat Dragon (escritorio, o web con "Import") y guardar `security/capturas/threat-dragon.png`.

**P10 — Captura de VS Code.**

1. Instalar la extensión "Semgrep" (publicador Semgrep).
2. Cmd+Shift+P → "Semgrep: Scan all files in workspace".
3. Abrir `app/routes/research.js`, donde el SSRF sigue presente.
4. Guardar `security/capturas/vscode-semgrep.png`.

Alternativa: la extensión "SARIF Viewer" con `security/reportes/antes/semgrep.sarif`.

**P11 — Defensa oral.** Ambos integrantes repasan:
- `pipeline.md` y `politica-de-bloqueo.md`;
- un hallazgo corregido cada uno;
- el mecanismo de trinquete;
- la demo en vivo: abrir PR-E1 y mostrar el bloqueo.

**P12 — PDF final.**
1. Con las capturas ya en `security/capturas/`, ejecutar `bash security/scripts/generar-pdf.sh`.
2. Commit y PR. Con P7 activa, el PR necesita la aprobación del otro integrante.
3. Subir el PDF a la plataforma del curso si se pide (Q3).

## Preguntas abiertas

- **Q1.** ¿La API de Dependency-Track 5.2.1 local responde a través del frontend (`127.0.0.1:8081/api`), o hay que publicar el puerto del apiserver en 127.0.0.1? Se resuelve con el `curl` de P3. Modificar el compose de DT le corresponde al usuario.
- **Q2 (la más urgente).** ¿Cuál es el usuario de GitHub de Luis André Morales, y ya es colaborador del fork?
  - Con P7 (`enforce_admins` y 1 aprobación), todo PR posterior necesita su aprobación: los enlaces de G16 y el PDF final con capturas.
  - Si no está disponible hoy, la alternativa la decide el usuario: `required_approving_review_count: 0`, manteniendo el PR obligatorio y los checks requeridos, y documentando la desviación en la política.
- **Q3.** ¿El PDF se entrega solo en el repo o también en la plataforma del curso? ¿Cuál es la hora límite exacta? Eso fija el corte para G13 (baja prioridad) y G12 (margen).
- **Q4.** ¿Se acepta que la línea base de Trivy de G1 (imagen node:12) tenga muchas entradas generadas a partir de la salida real, sabiendo que G4 las elimina? Si no, G4 tendría que ir antes que G1 y se perdería el "antes" real del pipeline.
