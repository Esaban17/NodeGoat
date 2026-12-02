# Pipeline DevSecOps de NodeGoat

Workflow: [`.github/workflows/devsecops.yml`](../.github/workflows/devsecops.yml). Corre en cada `pull_request` hacia `main`.
La política de qué bloquea cada gate y cómo se pide una excepción está en [`politica-de-bloqueo.md`](politica-de-bloqueo.md).

## Jobs y dependencias

```
secretos ─┐
sast ─────┼─► build ─┬─► iac ──┐
sca ──────┘          └─► dast ─┴─► publicacion (if: always())
```

| # | Job | `needs` | Qué hace | Archivos que produce (artefacto) |
|---|---|---|---|---|
| 1 | `secretos` | — | Gitleaks `dir` sobre el árbol del PR | `reportes-secretos`: `gitleaks.json` |
| 2 | `sast` | — | Semgrep (`p/default`, `p/owasp-top-ten`, `.semgrep/`): reporte completo, prueba de reglas propias y gate con `--baseline-commit`; después, pruebas de propiedades (fast-check) de los validadores de entrada | `reportes-sast`: `semgrep.sarif`, `semgrep.json` |
| 3 | `sca` | — | Syft (SBOM CycloneDX) → Grype (con VEX) → Grant (licencias) | `reportes-sca`: `sbom.cdx.json`, `grype.json`, `grant.json` |
| 4 | `build` | `secretos`, `sast`, `sca` | `docker build -f infra/Dockerfile` una sola vez y `docker save` | `imagen`: `imagen.tar` (1 día) |
| 5 | `iac` | `build` | Trivy sobre la imagen (reporte completo y gate de SO) y Checkov sobre `infra/` | `reportes-iac`: `trivy-image.json`, `results_json.json` |
| 6 | `dast` | `build` | Descarga de la imagen de ZAP con reintento, compose con la imagen del build, humo de login, ZAP baseline (gate) y ZAP AF autenticado como `user1` (gate) | `reportes-dast`: `zap-baseline.{html,json,xml}`, `zap-auth.{html,json}`, `zap-auth-sitestree.yaml`, `compose.log` |
| 7 | `publicacion` | todos | Descarga `reportes-*`; publica en Dependency-Track y DefectDojo solo si existen los secretos | resumen del job |

Reglas comunes: `permissions: contents: read` global (ningún job lo amplía), `actions/checkout` con
`persist-credentials: false`, `timeout-minutes` en cada job, primero los pasos de reporte y luego los
gates, `if: ${{ !cancelled() }}` en los gates encadenados y `if: always()` en la subida de artefactos
(`retention-days: 30`). Si falla una etapa 1–3, `build`, `iac` y `dast` quedan *skipped* y el merge sigue
bloqueado por el check que falló.

## Herramientas, versiones confirmadas y por qué

Todas corren como imagen Docker fijada por digest (ADR `herramientas-por-etapa`), así el comando es
idéntico en CI y en local. Los digests se obtuvieron el 2026-12-02 con `docker buildx imagetools inspect`
y los SHA de las acciones con `gh api repos/<owner>/<repo>/git/ref/tags/<tag>`.

| Etapa | Herramienta | Versión (confirmada con `version`/`--version`) | Por qué |
|---|---|---|---|
| Secretos | Gitleaks | v8.30.1 | Herramienta de clase; modo `dir` + `.gitleaksignore` por fingerprint |
| SAST | Semgrep | 1.187.0 | Packs de clase, reglas propias, SARIF y `--baseline-commit` (trinquete sin anotar el código) |
| SAST (pruebas de propiedades) | fast-check sobre `node --test` | fast-check 4.11.0, Node 22 | Comprueba con entradas generadas que `app/security/validate.js` nunca ejecuta lo que recibe; se instala fuera del árbol, con versión exacta y sin scripts, así no entra en `package.json` ni en el SBOM |
| SBOM | Syft | 1.57.2 | CycloneDX desde `package-lock.json`; ya excluye devDependencies (sin `cypress`) |
| Vulnerabilidades | Grype | 0.122.1 | Consume el SBOM y el VEX OpenVEX |
| Licencias | Grant | 0.8.0 | Mismo SBOM; lee las licencias declaradas por Syft |
| IaC | Checkov | 3.4.14 | Dockerfile, y Ansible si se añade un playbook, con una sola herramienta |
| Imagen | Trivy | 0.77.0 | Escanea el tar de la imagen construida (`--input`) |
| DAST | OWASP ZAP | 2.17.1 (`stable` tenía el mismo digest) | Baseline como gate y Automation Framework para el escaneo autenticado |

Acciones (únicas de terceros, todas oficiales): `actions/checkout` v7.0.1, `actions/upload-artifact`
v7.0.2, `actions/download-artifact` v8.0.2 y `actions/setup-node` v7.1.0 (Node 22 para las pruebas de propiedades), fijadas por SHA de commit con el tag en comentario.

### Ajustes respecto de los flags orientativos del spec (confirmados con la versión fijada)

- **Semgrep `--test`**: `semgrep --test .semgrep/` responde "No unit tests found" y sale con 0 porque
  `.semgrep` es un directorio oculto; un gate que pasa sin probar nada no sirve. Se usa
  `semgrep --test --config .semgrep/nodegoat.yml .semgrep/nodegoat.js`, que corre las 4 reglas y sale
  con 1 si una anotación `ruleid:`/`ok:` no se cumple (verificado rompiendo un fixture).
- **Gitleaks**: se añade `--verbose` para que el log del gate muestre archivo, línea y regla (con
  `--redact`, el secreto no aparece). En modo `dir` los fingerprints llevan el prefijo `/src/`.
- **Grant 0.8.0** solo admite **lista permitida** (`allow`; todo lo demás se rechaza), así que el gate
  no es "deny GPL/AGPL/SSPL" sino "solo MIT, ISC, Apache-2.0, BSD-2/3-Clause, 0BSD, CC0-1.0, Unlicense":
  GPL, LGPL, AGPL y SSPL quedan rechazadas (verificado con un SBOM de prueba) y también cualquier licencia
  no revisada (MPL, CC-BY…). Decisión y alternativa descartada (`trivy fs --scanners license`) en el ADR
  [`licencias-lista-permitida-grant`](../docs/decisions/2026-12-02-licencias-lista-permitida-grant.md).
  `require-license: false` porque el lockfile solo declara licencia en 67 de los 384 paquetes del SBOM
  (`security/reportes/antes/grant.json`: 317 `unlicensed`). **Limitación vigente:** esas 67 licencias
  eran de paquetes incluidos dentro de una dependencia de `forever`; al quitarla (PR #5), 126 de los 127
  paquetes del SBOM quedan sin licencia declarada y el gate pasa sin evaluar licencias de terceros. Para
  que las evalúe, el SBOM debe generarse con las dependencias instaladas (próximo paso del proyecto).
- **Checkov**: con varias salidas, `--output-file-path` recibe un archivo por salida
  (`console,reportes/results_json.json`); con un directorio falla con `IsADirectoryError`. Se añaden
  `--quiet --compact` para que el log muestre solo los checks fallidos.
- **Trivy (gate)**: se añade `--scanners vuln`. El gate de la imagen evalúa las vulnerabilidades de los
  paquetes del SO base; los secretos los cubre el job `secretos` (Gitleaks sobre el árbol), así que no se
  repiten aquí. (En el run "antes", el escáner de secretos de Trivy, activo por defecto, habría hecho fallar
  este gate por `artifacts/cert/server.key`, que viajaba en la imagen: consta en
  `security/reportes/antes/trivy-image.json`. G6 borró esa llave y ya no se copia.) El reporte completo sí
  incluye secretos.
- **ZAP AF, verificación de que la sesión es la de `user1`** (dos gates):
  1. *Gate · ZAP AF autenticado como user1*: el job `spider` del plan lleva dos pruebas `stats` con
     `onFail: error` sobre estadísticas de autenticación **por sitio** (`site: http://localhost:4000`; sin
     `site` valen 0 siempre): `stats.auth.success >= 1` (el login con las credenciales de `user1` devolvió
     una respuesta con `loggedInRegex`) y `stats.auth.state.loggedin >= 1` (el spider recorrió páginas con
     esa sesión). Si fallan, `zap.sh` sale con 1 y el plan se detiene (`failOnError: true`), sin reportes
     `zap-auth.*`. Para que ninguna otra sesión pueda pasar por la de `user1`, el contexto excluye
     `http://localhost:4000/signup.*` y el spider usa `postForm: false`: no puede registrarse ni modificar
     el perfil de `user1`.
  2. *Gate · el escaneo autenticado llegó a /profile*: el job `export` de ZAP 2.17.1 no acepta `type: url`
     con `source: sitestree` ("only YAML is supported"), así que se exporta el árbol en YAML
     (`zap-auth-sitestree.yaml`) y se busca `url: http://localhost:4000/profile`.

  Pruebas locales (2026-12-02, ZAP 2.17.1 por digest, app del branch en el puerto 4121, ZAP con
  `--network container:nodegoat-g1fix-web-1`; usuarios contados con
  `docker exec nodegoat-g1fix-mongo-1 mongo nodegoat --quiet --eval 'db.users.count()'`):

  | Prueba | Comando | Resultado |
  |---|---|---|
  | Positiva (plan tal cual) | `docker run … -v "$PWD/.zap:/zap/wrk/.zap:ro" … zap.sh -cmd -autorun /zap/wrk/.zap/plan.yaml` y luego `grep -n 'url: http://localhost:4000/profile' reportes/zap-auth-sitestree.yaml` | `login de user1 correcto [1 >= 1]`, `respuestas con sesión de user1 [8 >= 1]`, "Automation plan succeeded!", **rc=0**; `/profile` encontrado (rc=0). Usuarios: 3 → 3 |
  | Negativa (copia del plan con `password: Wrong_999`, montada desde otra carpeta) | el mismo `zap.sh`, y el mismo `grep` | `login de user1 correcto [0 < 1]`, `respuestas con sesión de user1 [0 < 1]`, "Automation plan failures", **rc=1**; no se genera `zap-auth-sitestree.yaml` → el `grep` falla (rc=2). Usuarios: 3 → 3 (admin, user1, user2) |

  Antes de este cambio, con la contraseña incorrecta el spider se registraba por `/signup` (usuario
  nuevo `ZAP` en Mongo), recorría `/profile` con esa sesión y la comprobación pasaba. Con la exclusión
  y `postForm: false`, y las pruebas `stats` con `onFail: info` (sin detener el plan), la contraseña
  incorrecta tampoco llegó a `/profile` (0 coincidencias en el árbol exportado).

  En la prueba positiva el spider recorrió 35 URLs, entre ellas las protegidas `/dashboard`, `/profile`,
  `/contributions`, `/allocations/2` (el `_id` de `user1`), `/memos` y `/learn`, y el reporte tuvo las
  mismas reglas que `security/reportes/antes/zap-auth.json`. El plan anterior llegaba a más URLs (118 en
  el runner) porque el spider también se registraba y enviaba formularios. Por eso los conteos de
  `zap-auth.*` posteriores no son comparables uno a uno con los de `antes/`.
  En el runner, la evidencia está en el log del paso del AF del job `dast`:
  `test of type stats passed: login de user1 correcto` y `… passed: respuestas con sesión de user1`.
- **ZAP AF**: el contexto excluye además `http://localhost:4000/research.*`, porque esa ruta hace
  peticiones salientes con la URL del request (SSRF) y el spider la dispararía contra hosts externos.
- **DAST**: el baseline y el AF solo corren si la prueba de humo pasó (login roto → el job falla antes de ZAP).
- **DAST, descarga de la imagen de ZAP**: paso propio con hasta 3 intentos (`docker pull`, 15 s entre
  intentos). Existe porque en el Run 2 `ghcr.io` respondió "not found"/EOF al servir la imagen y ZAP no
  llegó a ejecutarse. No es un gate: solo reintenta la descarga de la misma imagen fijada por digest; si
  los 3 intentos fallan, el job falla.
- **DAST, complementos de ZAP**: `zap-baseline.py` actualiza los complementos al arrancar, así que las
  reglas pasivas del runner pueden cambiar entre runs (así aparecieron 10049, 10063, 10099, 10110 y 90004,
  que en local no existen). Una regla nueva que no está en `rules.tsv` cuenta como WARN y no bloquea; se
  clasifica en el siguiente PR (ADR [`zap-reglas-que-disparan-en-warn`](../docs/decisions/2026-12-02-zap-reglas-que-disparan-en-warn.md)).
  El AF (`zap.sh -cmd -autorun`) no actualiza complementos.
- **Dependabot** actualiza los SHAs de las acciones (`github-actions`), `package-lock.json` (`npm`), la
  imagen base de `infra/Dockerfile` (`docker`) y el digest de `mongo` de `infra/docker-compose.yml`
  (`docker-compose`), pero **no** los digests de las herramientas del bloque `env:` del workflow: esos se
  actualizan a mano (`docker buildx imagetools inspect <imagen>:<tag>`).

## Reproducir en local (Docker)

Desde la raíz del repo. Detrás de un proxy con inspección TLS, monta la CA en cada contenedor (nunca
se desactiva TLS); en GitHub Actions no hace falta:

```bash
export EXTRA_CA_BUNDLE=/ruta/a/ca-bundle.pem
CA=(-v "$EXTRA_CA_BUNDLE:/etc/ssl/extra-ca.pem:ro" -e SSL_CERT_FILE=/etc/ssl/extra-ca.pem \
    -e REQUESTS_CA_BUNDLE=/etc/ssl/extra-ca.pem -e NODE_EXTRA_CA_CERTS=/etc/ssl/extra-ca.pem)
# Las imágenes se leen del bloque env: del workflow para no duplicar digests
img() { grep -E "^  $1:" .github/workflows/devsecops.yml | awk '{print $2}'; }
mkdir -p reportes

# 1. secretos
docker run --rm -v "$PWD:/src" -w /src "$(img GITLEAKS_IMG)" dir /src --config .gitleaks.toml --redact --verbose --no-banner --report-format json --report-path reportes/gitleaks.json
# 2. sast (reporte, pruebas de reglas, gate contra main)
docker run --rm "${CA[@]}" -v "$PWD:/src" -w /src "$(img SEMGREP_IMG)" semgrep scan --config p/default --config p/owasp-top-ten --config .semgrep/ --metrics=off --sarif-output=reportes/semgrep.sarif --json-output=reportes/semgrep.json
docker run --rm -v "$PWD:/src" -w /src "$(img SEMGREP_IMG)" semgrep --test --config .semgrep/nodegoat.yml .semgrep/nodegoat.js
docker run --rm "${CA[@]}" -v "$PWD:/src" -w /src -e BASE_SHA="$(git merge-base HEAD origin/main)" "$(img SEMGREP_IMG)" sh -c 'git config --global --add safe.directory /src && semgrep scan --config p/default --config p/owasp-top-ten --config .semgrep/ --metrics=off --severity ERROR --error --baseline-commit "$BASE_SHA"'
# 2b. sast: pruebas de propiedades (Node 18 o superior; detrás de un proxy con inspección TLS, NODE_EXTRA_CA_CERTS="$EXTRA_CA_BUNDLE")
npm install --prefix "${TMPDIR:-/tmp}/fc" --ignore-scripts fast-check@4.11.0
NODE_PATH="${TMPDIR:-/tmp}/fc/node_modules" node --test test/security/validate.prop.test.js
# 3. sca
docker run --rm "${CA[@]}" -v "$PWD:/src" -w /src "$(img SYFT_IMG)" scan dir:/src --exclude './security/**' --exclude './reportes/**' --exclude './.semgrep/**' -o cyclonedx-json=reportes/sbom.cdx.json
docker run --rm "${CA[@]}" -v "$PWD:/src" -w /src "$(img GRYPE_IMG)" sbom:reportes/sbom.cdx.json -c .grype.yaml --vex security/vex/nodegoat.openvex.json --only-fixed --fail-on critical
docker run --rm -v "$PWD:/src" -w /src "$(img GRANT_IMG)" check reportes/sbom.cdx.json -c .grant.yaml -f reportes/grant.json
# 4. build (con la CA como secreto de BuildKit; no queda en la imagen)
docker build --secret id=extra_ca,src="$EXTRA_CA_BUNDLE" -f infra/Dockerfile -t nodegoat:ci . && docker save nodegoat:ci -o imagen.tar
# 5. iac
docker run --rm "${CA[@]}" -v "$PWD:/src" -w /src "$(img CHECKOV_IMG)" -d infra --framework dockerfile ansible --config-file .checkov.yaml --quiet --compact -o cli -o json --output-file-path console,reportes/results_json.json
docker run --rm "${CA[@]}" -v "$PWD:/src" -w /src "$(img TRIVY_IMG)" image --input imagen.tar --scanners vuln --pkg-types os --severity HIGH,CRITICAL --ignore-unfixed --ignorefile .trivyignore.yaml --vex security/vex/nodegoat.openvex.json --exit-code 1
rm imagen.tar
# 6. dast: proyecto y puerto propios (el 4000 puede estar ocupado por otra instancia)
export COMPOSE_PROJECT_NAME=nodegoat-local HOST_PORT=4100
NODEGOAT_IMAGE=nodegoat:ci docker compose -f infra/docker-compose.yml up -d --no-build --wait
curl -s -o /dev/null -w '%{redirect_url}\n' -d 'userName=user1&password=User1_123' http://localhost:4100/login   # …/dashboard
chmod a+w reportes
# En macOS no hay --network host: ZAP comparte la red del contenedor web, así localhost:4000 es la app
docker run --rm --network container:nodegoat-local-web-1 -v "$PWD/.zap:/zap/wrk/.zap:ro" -v "$PWD/reportes:/zap/wrk/out:rw" "$(img ZAP_IMG)" zap-baseline.py -t http://localhost:4000 -c .zap/rules.tsv -I -m 2 -r out/zap-baseline.html -J out/zap-baseline.json -x out/zap-baseline.xml
docker run --rm --network container:nodegoat-local-web-1 -v "$PWD/.zap:/zap/wrk/.zap:ro" -v "$PWD/reportes:/zap/wrk/out:rw" "$(img ZAP_IMG)" zap.sh -cmd -autorun /zap/wrk/.zap/plan.yaml
grep -n 'url: http://localhost:4000/profile' reportes/zap-auth-sitestree.yaml
docker compose -f infra/docker-compose.yml down -v
```

`reportes/` está en `.gitignore`. ZAP solo se apunta a `localhost` (el contenedor propio).
