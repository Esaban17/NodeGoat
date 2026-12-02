#!/usr/bin/env bash
# Prueba el guard de ZAP de escanear-local.sh sin usar Docker: todo objetivo que no sea la app local, y todo valor
# del entorno que pueda alterar el plan de ZAP, se rechaza antes de cualquier etapa.
#   uso: bash security/scripts/test-guard-zap.sh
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
# Las otras variables que llegan al plan de ZAP (minutos) o al curl de humo (puerto) solo admiten dígitos.
inyeccion=$'1}\n  - type: requestor\n    requests:\n      - {url: "http://evil.example/", method: GET}'
otra() { env "$1" bash security/scripts/escanear-local.sh etapa-de-prueba 2>&1; }
for v in "ZAP_FULL_MINUTOS=$inyeccion" 'ZAP_FULL_MINUTOS=1}' 'ZAP_FULL_MINUTOS=5 ' 'HOST_PORT=4100@evil.example' 'HOST_PORT=41 00'; do
  otra "$v" | grep -q 'valor rechazado' || { echo "NO rechazó: ${v%%$'\n'*}"; fallos=$((fallos + 1)); }
done
otra 'ZAP_FULL_MINUTOS=' | grep -q 'etapa desconocida' || { echo 'rechazó ZAP_FULL_MINUTOS vacío (vale el valor por defecto, 30)'; fallos=$((fallos + 1)); }
otra 'ZAP_FULL_MINUTOS=5' | grep -q 'etapa desconocida' || { echo 'rechazó ZAP_FULL_MINUTOS=5'; fallos=$((fallos + 1)); }
otra 'HOST_PORT=4100' | grep -q 'etapa desconocida' || { echo 'rechazó HOST_PORT=4100'; fallos=$((fallos + 1)); }
echo "guard de ZAP: ${#malos[@]} objetivos y 5 valores rechazados, ${#buenos[@]} objetivos y 3 valores aceptados; fallos: $fallos"
[[ $fallos -eq 0 ]]
