#!/usr/bin/env bash
# Prueba el guard de ZAP de escanear-local.sh sin usar Docker: todo objetivo que no sea la app local se
# rechaza antes de cualquier etapa, aunque ZAP_NET venga del entorno.   uso: bash security/scripts/test-guard-zap.sh
set -u
cd "$(git rev-parse --show-toplevel)"
malos=('http://evil.example' 'http://localhost.evil.com' 'http://localhost@evil.com' 'https://localhost:4000'
  'http://127.0.0.1.nip.io' 'http://[::1]:4000' 'http://localhost/", "http://evil.example'
  $'http://localhost/\nhttp://evil.example' 'http://localhost:4000/?x=http://evil.example')
buenos=('http://localhost:4000' 'http://127.0.0.1:4000' 'http://localhost' 'http://localhost:4000/login')
fallos=0
# "etapa-de-prueba" no existe: si el guard deja pasar, el script termina con "etapa desconocida" sin correr nada.
salida() { ZAP_NET=host ZAP_TARGET="$1" bash security/scripts/escanear-local.sh etapa-de-prueba 2>&1; }
for t in "${malos[@]}"; do
  salida "$t" | grep -q 'objetivo de ZAP rechazado' || { echo "NO rechazó: $t"; fallos=$((fallos + 1)); }
done
for t in "${buenos[@]}"; do
  salida "$t" | grep -q 'etapa desconocida' || { echo "rechazó un objetivo local: $t"; fallos=$((fallos + 1)); }
done
echo "guard de ZAP: ${#malos[@]} rechazos y ${#buenos[@]} aceptaciones esperados; fallos: $fallos"
[[ $fallos -eq 0 ]]
