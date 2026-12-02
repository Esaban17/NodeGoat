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
| 2 | `sast` | — | Semgrep (`p/default`, `p/owasp-top-ten`, `.semgrep/`): reporte completo, prueba de reglas propias y gate con `--baseline-commit` | `reportes-sast`: `semgrep.sarif`, `semgrep.json` |
| 3 | `sca` | — | Syft (SBOM CycloneDX) → Grype (con VEX) → Grant (licencias) | `reportes-sca`: `sbom.cdx.json`, `grype.json`, `grant.json` |
| 4 | `build` | `secretos`, `sast`, `sca` | `docker build -f infra/Dockerfile` una sola vez y `docker save` | `imagen`: `imagen.tar` (1 día) |
| 5 | `iac` | `build` | Trivy sobre la imagen (reporte completo y gate de SO) y Checkov sobre `infra/` | `reportes-iac`: `trivy-image.json`, `results_json.json` |
| 6 | `dast` | `build` | Compose con la imagen del build, humo de login, ZAP baseline (gate) y ZAP AF autenticado | `reportes-dast`: `zap-baseline.{html,json,xml}`, `zap-auth.{html,json}`, `zap-auth-sitestree.yaml`, `compose.log` |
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
| SBOM | Syft | 1.57.2 | CycloneDX desde `package-lock.json`; ya excluye devDependencies (sin `cypress`) |
| Vulnerabilidades | Grype | 0.122.1 | Consume el SBOM y el VEX OpenVEX |
| Licencias | Grant | 0.8.0 | Mismo SBOM; lee las licencias declaradas por Syft |
| IaC | Checkov | 3.4.14 | Dockerfile y Ansible con una sola herramienta |
| Imagen | Trivy | 0.77.0 | Escanea el tar de la imagen construida (`--input`) |
| DAST | OWASP ZAP | 2.17.1 (`stable` tenía el mismo digest) | Baseline como gate y Automation Framework para el escaneo autenticado |

Acciones (únicas de terceros, todas oficiales): `actions/checkout` v7.0.1, `actions/upload-artifact`
v7.0.2 y `actions/download-artifact` v8.0.2, fijadas por SHA de commit con el tag en comentario.

### Ajustes respecto de los flags orientativos del spec (confirmados con la versión fijada)

- **Semgrep `--test`**: `semgrep --test .semgrep/` responde "No unit tests found" y sale con 0 porque
  `.semgrep` es un directorio oculto; un gate que pasa sin probar nada no sirve. Se usa
  `semgrep --test --config .semgrep/nodegoat.yml .semgrep/nodegoat.js`, que corre las 4 reglas y sale
  con 1 si una anotación `ruleid:`/`ok:` no se cumple (verificado rompiendo un fixture).
- **Gitleaks**: se añade `--verbose` para que el log del gate muestre archivo, línea y regla (con
  `--redact`, el secreto no aparece). En modo `dir` los fingerprints llevan el prefijo `/src/`.
- **Grant 0.8.0** solo admite **lista permitida** (`allow`; todo lo demás se rechaza). La política
  "deny GPL/AGPL/SSPL" se implementa permitiendo solo licencias permisivas (MIT, ISC, Apache-2.0,
  BSD-2/3-Clause, 0BSD, CC0-1.0, Unlicense): GPL, LGPL, AGPL y SSPL quedan rechazadas (verificado con un
  SBOM de prueba). `require-license: false` porque la mayoría de componentes del SBOM no declaran
  licencia en el lockfile. No hizo falta el respaldo con `trivy fs --scanners license`.
- **Checkov**: con varias salidas, `--output-file-path` recibe un archivo por salida
  (`console,reportes/results_json.json`); con un directorio falla con `IsADirectoryError`. Se añaden
  `--quiet --compact` para que el log muestre solo los checks fallidos.
- **Trivy (gate)**: se añade `--scanners vuln`. Sin él, el escáner de secretos (activo por defecto)
  haría fallar el gate de SO por la llave `artifacts/cert/server.key` copiada en la imagen, que ya
  bloquea `secretos`. El reporte completo sí incluye secretos.
- **ZAP AF**: el job `export` de ZAP 2.17.1 no acepta `type: url` con `source: sitestree` ("only YAML is
  supported"). Se exporta el árbol del sitio en YAML (`zap-auth-sitestree.yaml`) y la comprobación es
  `grep 'url: http://localhost:4000/profile'`. Sin autenticación, el spider no descubre `/profile`
  (ninguna página pública la enlaza): con la contraseña cambiada en el plan, la comprobación falla
  (prueba negativa local, ver la descripción del PR).
- **ZAP AF**: el contexto excluye además `http://localhost:4000/research.*`, porque esa ruta hace
  peticiones salientes con la URL del request (SSRF) y el spider la dispararía contra hosts externos.
- **DAST**: el baseline y el AF solo corren si la prueba de humo pasó (login roto → el job falla antes de ZAP).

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
