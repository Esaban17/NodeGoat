#!/usr/bin/env bash
# Corre en local las etapas del pipeline devsecops con los mismos comandos e imágenes fijadas del workflow.
#   uso: security/scripts/escanear-local.sh <secretos|sast|sca|iac|dast|dast-full|todo>
# Reportes en ./reportes (ignorado por git). Termina con 1 si falla algún gate de las etapas pedidas.
# Variables: EXTRA_CA_BUNDLE (CA de un proxy con inspección TLS; nunca se desactiva TLS),
#   COMPOSE_PROJECT_NAME (nodegoat-local), HOST_PORT (4100), IMAGE (nodegoat:escaneo-local),
#   ZAP_TARGET (http://localhost:4000), ZAP_FULL_MINUTOS (tope del escaneo activo, 30).
# ZAP comparte la red del contenedor web: "localhost" es la propia app. Cualquier otro host se rechaza.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"

WF=.github/workflows/devsecops.yml
R=reportes
PROJECT="${COMPOSE_PROJECT_NAME:-nodegoat-local}"
IMAGE="${IMAGE:-nodegoat:escaneo-local}"
ZAP_TARGET="${ZAP_TARGET:-http://localhost:4000}"
export HOST_PORT="${HOST_PORT:-4100}"
fallos=0
ZAP_NET=""  # la red de ZAP la fija app_up; nunca se lee del entorno
mkdir -p "$R"

# Imagen fijada (repo:tag@sha256) leída del bloque env: del workflow, para no duplicar digests.
img() {
  local v
  v=$(grep -E "^  $1: " "$WF" | awk '{print $2}')
  [[ "$v" == *@sha256:* ]] || { echo "no encuentro $1 fijada por digest en $WF" >&2; exit 2; }
  echo "$v"
}

# CA corporativa opcional, montada en cada contenedor.
CA=()
[[ -z "${EXTRA_CA_BUNDLE:-}" || -f "$EXTRA_CA_BUNDLE" ]] || { echo "EXTRA_CA_BUNDLE no existe: $EXTRA_CA_BUNDLE" >&2; exit 2; }
if [[ -n "${EXTRA_CA_BUNDLE:-}" ]]; then
  CA=(-v "$EXTRA_CA_BUNDLE:/etc/ssl/extra-ca.pem:ro" -e SSL_CERT_FILE=/etc/ssl/extra-ca.pem
      -e REQUESTS_CA_BUNDLE=/etc/ssl/extra-ca.pem -e NODE_EXTRA_CA_CERTS=/etc/ssl/extra-ca.pem)
fi
run() { docker run --rm ${CA[@]+"${CA[@]}"} -v "$PWD:/src" -w /src "$@"; }

# Evalúa todos los gates de la etapa (como `!cancelled()` en CI) y cuenta los que fallan.
gate() {
  if "$@"; then return 0; fi
  echo "::error:: gate fallido: ${*:1:3} …" >&2
  fallos=$((fallos + 1))
}

# Todo valor del entorno que llega a ZAP o al curl de humo se valida aquí. El objetivo y los minutos van tal cual
# al plan YAML de ZAP: la ruta solo admite caracteres que no pueden cerrar una cadena, y los otros dos, dígitos.
guard_zap() {
  if [[ ! "$ZAP_TARGET" =~ ^http://(localhost|127\.0\.0\.1)(:[0-9]+)?(/[A-Za-z0-9._~/-]*)?$ ]]; then
    echo "objetivo de ZAP rechazado: '$ZAP_TARGET' (solo http://localhost o http://127.0.0.1)" >&2
    exit 2
  fi
  if [[ ! "${ZAP_FULL_MINUTOS:-30}" =~ ^[0-9]+$ || ! "$HOST_PORT" =~ ^[0-9]+$ ]]; then
    echo "valor rechazado: ZAP_FULL_MINUTOS y HOST_PORT solo admiten dígitos" >&2
    exit 2
  fi
}
guard_zap  # siempre, antes de cualquier etapa (prueba: security/scripts/test-guard-zap.sh)

secretos() {
  gate run "$(img GITLEAKS_IMG)" dir /src --config .gitleaks.toml --redact --verbose --no-banner \
    --report-format json --report-path "$R/gitleaks.json"
}

sast() {
  local cfg=(--config p/default --config p/owasp-top-ten --config .semgrep/ --metrics=off) gitdir
  run "$(img SEMGREP_IMG)" semgrep scan "${cfg[@]}" --sarif-output="$R/semgrep.sarif" --json-output="$R/semgrep.json"
  gate run "$(img SEMGREP_IMG)" semgrep --test --config .semgrep/nodegoat.yml .semgrep/nodegoat.js
  # En un worktree, .git apunta al repo principal: se monta en la misma ruta para que git funcione dentro.
  gitdir=$(cd "$(git rev-parse --git-common-dir)" && pwd)
  gate run -v "$gitdir:$gitdir:ro" -e BASE_SHA="$(git merge-base HEAD origin/main)" "$(img SEMGREP_IMG)" sh -c \
    "git config --global --add safe.directory /src && semgrep scan ${cfg[*]} --severity ERROR --error --baseline-commit \"\$BASE_SHA\""
  local fc="${TMPDIR:-/tmp}/nodegoat-fc"
  NODE_EXTRA_CA_CERTS="${EXTRA_CA_BUNDLE:-}" npm install --prefix "$fc" --ignore-scripts --silent fast-check@4.11.0
  gate env NODE_PATH="$fc/node_modules" node --test test/security/validate.prop.test.js
}

sca() {
  local vex=(-c .grype.yaml --vex security/vex/nodegoat.openvex.json)
  run "$(img SYFT_IMG)" scan dir:/src --exclude './security/**' --exclude './reportes/**' --exclude './.semgrep/**' \
    -o cyclonedx-json="$R/sbom.cdx.json"
  run "$(img GRYPE_IMG)" "sbom:$R/sbom.cdx.json" "${vex[@]}" -o json --file "$R/grype.json"
  gate run "$(img GRYPE_IMG)" "sbom:$R/sbom.cdx.json" "${vex[@]}" --only-fixed --fail-on critical
  gate run "$(img GRANT_IMG)" check "$R/sbom.cdx.json" -c .grant.yaml -f "$R/grant.json"
}

build() {
  local secreto=()
  [[ ${#CA[@]} -gt 0 ]] && secreto=(--secret "id=extra_ca,src=$EXTRA_CA_BUNDLE")
  docker build ${secreto[@]+"${secreto[@]}"} -f infra/Dockerfile -t "$IMAGE" .
}

iac() {
  build
  docker save "$IMAGE" -o imagen.tar
  run "$(img TRIVY_IMG)" image --input imagen.tar --format json -o "$R/trivy-image.json"
  gate run "$(img CHECKOV_IMG)" -d infra --framework dockerfile ansible --config-file .checkov.yaml --quiet --compact \
    -o cli -o json --output-file-path "console,$R/results_json.json"
  gate run "$(img TRIVY_IMG)" image --input imagen.tar --scanners vuln --pkg-types os --severity HIGH,CRITICAL \
    --ignore-unfixed --ignorefile .trivyignore.yaml --vex security/vex/nodegoat.openvex.json --exit-code 1
  rm -f imagen.tar
}

compose() { docker compose -p "$PROJECT" -f infra/docker-compose.yml "$@"; }
app_down() { compose logs --no-color > "$R/compose.log" 2>&1 || true; compose down -v; }

# Levanta la app (una vez) y deja en $ZAP_NET la red del contenedor web para ZAP.
app_up() {
  [[ -n "$ZAP_NET" ]] && return 0
  build
  trap app_down EXIT
  NODEGOAT_IMAGE="$IMAGE" compose up -d --no-build --wait
  ZAP_NET="container:$(compose ps -q web)"
  chmod a+w "$R"  # ZAP corre como uid 1000
}

zap() { docker run --rm --network "$ZAP_NET" -v "$PWD/.zap:/zap/wrk/.zap:ro" -v "$PWD/$R:/zap/wrk/out:rw" "$(img ZAP_IMG)" "$@"; }

humo() {
  local destino
  destino=$(curl -s -o /dev/null -w '%{redirect_url}' -d 'userName=user1&password=User1_123' "http://127.0.0.1:$HOST_PORT/login")
  echo "POST /login (user1) → ${destino:-<sin redirección>}"
  [[ "$destino" == */dashboard ]]
}

dast() {
  app_up
  gate humo
  gate zap zap-baseline.py -t "$ZAP_TARGET" -c .zap/rules.tsv -I -m 2 \
    -r out/zap-baseline.html -J out/zap-baseline.json -x out/zap-baseline.xml
  gate zap zap.sh -cmd -autorun /zap/wrk/.zap/plan.yaml
  gate grep -q 'url: http://localhost:4000/profile' "$R/zap-auth-sitestree.yaml"
}

# Escaneo activo autenticado (solo local; en CI no, porque puede tumbar la app). Mismo contexto que
# .zap/plan.yaml: excluye /logout, /signup (no crea cuentas) y /research (hace peticiones salientes).
dast_full() {
  app_up
  gate humo
  local t="$ZAP_TARGET" arranques
  cat > "$R/zap-full-plan.yaml" <<EOF
env:
  contexts:
    - name: nodegoat
      urls: ["$t"]
      includePaths: ["$t.*"]
      excludePaths: ["$t/logout.*", "$t/signup.*", "$t/research.*"]
      authentication:
        method: form
        parameters:
          loginPageUrl: $t/login
          loginRequestUrl: $t/login
          loginRequestBody: "userName={%username%}&password={%password%}&_csrf="
        verification:
          method: response
          loggedInRegex: '\Qhref="/logout"\E'
          loggedOutRegex: '\Qid="loginform"\E'
      sessionManagement:
        method: cookie
      users:
        - name: user1
          credentials: {username: user1, password: User1_123}
  parameters: {failOnError: true, failOnWarning: false, progressToStdout: true}
jobs:
  - type: requestor
    parameters: {user: user1}
    requests:
      - {url: "$t/contributions", method: POST, data: "preTax=10&afterTax=5&roth=5"}
      - {url: "$t/memos", method: POST, data: "memo=hola"}
      - {url: "$t/allocations/2?threshold=1", method: GET}
  - type: spider
    parameters: {context: nodegoat, user: user1, maxDuration: 3, postForm: false}
  - type: passiveScan-wait
    parameters: {maxDuration: 2}
  - type: activeScan
    parameters: {context: nodegoat, user: user1, maxScanDurationInMins: ${ZAP_FULL_MINUTOS:-30}}
  - type: passiveScan-wait
    parameters: {maxDuration: 2}
  - type: report
    parameters: {template: traditional-html, reportDir: /zap/wrk/out, reportFile: zap-full.html}
  - type: report
    parameters: {template: traditional-json, reportDir: /zap/wrk/out, reportFile: zap-full.json}
EOF
  SECONDS=0
  gate zap zap.sh -cmd -autorun /zap/wrk/out/zap-full-plan.yaml
  # El compose reinicia node si muere: cada arranque extra en el log es una caída durante el escaneo.
  arranques=$(compose logs web | grep -c 'Express http server listening' || true)
  echo "ZAP full: $((SECONDS / 60)) min; arranques de la app: $arranques (1 = no se cayó)" | tee "$R/zap-full-resumen.txt"
  gate humo
}

etapas=("$@")
[[ ${#etapas[@]} -eq 1 && "${etapas[0]}" == todo ]] && etapas=(secretos sast sca iac dast)
[[ ${#etapas[@]} -gt 0 ]] || { sed -n '2,3p' "$0"; exit 2; }
for e in "${etapas[@]}"; do
  case "$e" in
    secretos | sast | sca | iac | dast) echo "== $e"; "$e" ;;
    dast-full) echo "== $e"; dast_full ;;
    *) echo "etapa desconocida: $e" >&2; exit 2 ;;
  esac
done
echo "gates fallidos: $fallos"
[[ $fallos -eq 0 ]]
