#!/usr/bin/env bash
# Regenera nodegoat.json (modelo de Threat Dragon v2), amenazas.md y los SVG de security/diseño/img/ desde tools/.
# Requisitos: python3 3.9 o superior. No usa graphviz ni navegador.
#   bash security/threat-model/tools/generar.sh
set -euo pipefail
cd "$(dirname "$0")/.."   # security/threat-model
IMG="../diseño/img"
mkdir -p "$IMG"
python3 -B tools/dfd.py nodegoat.json
python3 -B tools/render.py nodegoat.json "$IMG"
python3 -B tools/amenazas_md.py ../..
echo "Listo: nodegoat.json, amenazas.md y security/diseño/img/{dfd_nivel0,dfd_nivel1,arquitectura}.svg"
