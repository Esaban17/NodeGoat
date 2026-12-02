#!/usr/bin/env bash
# Publica los reportes del pipeline devsecops.
#   publicar.sh dt <dir-reportes>   SBOM (sbom.cdx.json) → Dependency-Track   (DT_URL, DT_API_KEY)
#   publicar.sh dd <dir-reportes>   reportes de cada etapa → DefectDojo      (DD_URL, DD_TOKEN)
# Mismo script en CI (job `publicacion`) y en local. Si EXTRA_CA_BUNDLE apunta a un archivo, se usa
# como --cacert (proxy corporativo con inspección TLS). Nunca imprime los tokens.
set -euo pipefail

destino="${1:-}"
dir="${2:-}"
if [[ -z "$destino" || -z "$dir" || ! -d "$dir" ]]; then
  echo "uso: $0 <dt|dd> <dir-reportes>" >&2
  exit 2
fi

curl_opts=(--silent --show-error --fail-with-body)
if [[ -n "${EXTRA_CA_BUNDLE:-}" && -f "${EXTRA_CA_BUNDLE}" ]]; then
  curl_opts+=(--cacert "$EXTRA_CA_BUNDLE")
fi

version="${VERSION:-${GITHUB_SHA:-$(git rev-parse --short HEAD)}}"

case "$destino" in
  dt)
    : "${DT_URL:?falta DT_URL}" "${DT_API_KEY:?falta DT_API_KEY}"
    sbom="$dir/sbom.cdx.json"
    [[ -f "$sbom" ]] || { echo "no existe $sbom" >&2; exit 1; }
    # La cabecera con la API key se pasa por stdin (-H @-) para que no aparezca en la lista de procesos.
    printf 'X-Api-Key: %s\n' "$DT_API_KEY" | curl "${curl_opts[@]}" -X PUT "${DT_URL%/}/api/v1/bom" \
      -H @- \
      --form-string "autoCreate=true" \
      --form-string "projectName=nodegoat" \
      --form-string "projectVersion=$version" \
      -F "bom=@$sbom"
    echo
    echo "SBOM publicado en Dependency-Track (nodegoat $version)"
    ;;
  dd)
    : "${DD_URL:?falta DD_URL}" "${DD_TOKEN:?falta DD_TOKEN}"
    engagement="devsecops-${GITHUB_RUN_ID:-$(date +%Y-%m-%d)}"
    publicados=0
    # archivo:scan_type. PENDIENTE: verificar los nombres contra GET $DD_URL/api/v2/test_types/ de la instancia real (P3).
    for par in \
      "gitleaks.json:Gitleaks Scan" \
      "semgrep.sarif:SARIF" \
      "grype.json:Anchore Grype" \
      "results_json.json:Checkov Scan" \
      "trivy-image.json:Trivy Scan" \
      "zap-baseline.xml:ZAP Scan"; do
      archivo="$dir/${par%%:*}"
      tipo="${par#*:}"
      if [[ ! -f "$archivo" ]]; then
        echo "omitido: no existe $archivo"
        continue
      fi
      if ! respuesta=$(printf 'Authorization: Token %s\n' "$DD_TOKEN" | curl "${curl_opts[@]}" -X POST "${DD_URL%/}/api/v2/import-scan/" \
        -H @- \
        --form-string "auto_create_context=true" \
        --form-string "product_type_name=Universidad" \
        --form-string "product_name=NodeGoat" \
        --form-string "engagement_name=$engagement" \
        --form-string "scan_type=$tipo" \
        --form-string "version=$version" \
        -F "file=@$archivo"); then
        echo "falló la importación de ${par%%:*} en DefectDojo: $respuesta" >&2
        exit 1
      fi
      echo "publicado en DefectDojo: ${par%%:*} ($tipo)"
      publicados=$((publicados + 1))
    done
    echo "$publicados reportes publicados en DefectDojo (engagement $engagement)"
    ;;
  *)
    echo "destino desconocido: $destino (usa dt o dd)" >&2
    exit 2
    ;;
esac
