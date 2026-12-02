#!/usr/bin/env bash
# Genera el documento técnico security/informe/informe.pdf (15 a 25 páginas, 9 secciones) desde security/*.md.
#   uso: bash security/scripts/generar-pdf.sh [--borrador]
# Pasos: armar.py combina las fuentes -> pandoc las pasa a HTML con estilo.css -> Chrome las imprime a PDF.
# --borrador: no falla si falta una fuente (deja un recuadro PENDIENTE) ni si el total sale de 15 a 25 páginas.
# Requisitos: python3, pandoc, Google Chrome o Chromium, y pdfinfo (poppler).
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
BORRADOR=""; [[ "${1:-}" == "--borrador" ]] && BORRADOR="--borrador"
INF=security/informe
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT

CHROME="${CHROME:-}"
for c in "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" google-chrome chromium chromium-browser; do
  [[ -n "$CHROME" ]] && break
  if [[ -x "$c" ]] || command -v "$c" >/dev/null 2>&1; then CHROME="$c"; fi
done
for req in python3 pandoc pdfinfo; do command -v "$req" >/dev/null || { echo "falta $req" >&2; exit 1; }; done
[[ -n "$CHROME" ]] || { echo "falta Google Chrome o Chromium (defina CHROME=/ruta)" >&2; exit 1; }

python3 -B "$INF/armar.py" "$PWD" $BORRADOR > "$TMP/informe.md"
pandoc "$TMP/informe.md" -f markdown+pipe_tables+raw_html-implicit_figures -t html5 --standalone --embed-resources \
  --resource-path="$PWD" --css "$INF/estilo.css" --columns=100000 \
  --metadata title="Proyecto final: Desarrollo seguro de una aplicación" --metadata lang=es \
  -o "$TMP/informe.html"
if ! "$CHROME" --headless=new --disable-gpu --no-pdf-header-footer --print-to-pdf="$TMP/informe.pdf" \
  "file://$TMP/informe.html" >"$TMP/chrome.log" 2>&1 || [[ ! -s "$TMP/informe.pdf" ]]; then
  cat "$TMP/chrome.log" >&2; echo "Chrome no generó el PDF" >&2; exit 1
fi

# El PDF versionado solo se reemplaza si el nuevo cumple el límite (o si es un borrador).
paginas=$(pdfinfo "$TMP/informe.pdf" | awk '/^Pages:/ {print $2}')
if (( paginas < 15 || paginas > 25 )); then
  echo "El documento debe tener entre 15 y 25 páginas y tiene $paginas." >&2
  [[ -n "$BORRADOR" ]] || { echo "No se reemplazó $INF/informe.pdf." >&2; exit 1; }
fi
cp "$TMP/informe.pdf" "$INF/informe.pdf"
echo "Listo: $INF/informe.pdf ($paginas páginas)"
