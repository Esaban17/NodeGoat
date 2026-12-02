# Gates con trinquete: bloquean lo nuevo; la deuda existente queda en una línea base explícita por herramienta

- **Estado**: Aceptada
- **Fecha**: 2026-12-02
- **Feature / PR**: ssdlc-nodegoat · (PR G1)
- **Decidió**: flujo (spec aprobado)
- **Reemplazada en parte**: la fila de Licencias, por [licencias-lista-permitida-grant](./2026-12-02-licencias-lista-permitida-grant.md); el criterio de `rules.tsv`, por [zap-reglas-que-disparan-en-warn](./2026-12-02-zap-reglas-que-disparan-en-warn.md).

## Contexto
NodeGoat es vulnerable a propósito. Con un umbral ingenuo, todos los gates fallan en `main` y el pipeline nunca queda en verde. El enunciado prohíbe `|| true` y `continue-on-error` en los gates, y la rúbrica premia los "gates reales".

La clase 5 enseña dos cosas: "Bloquear solo lo nuevo: la deuda histórica va a un baseline con plan de reducción" y "cada herramienta debe terminar con error cuando se cumple la condición de bloqueo".

## Decisión
Cada gate usa el mecanismo nativo de su herramienta para separar la deuda existente de lo nuevo:

| Gate | Umbral que bloquea | Línea base de la deuda |
|---|---|---|
| Secretos (Gitleaks `dir`) | cualquier secreto | `.gitleaksignore` (fingerprints, con comentario de justificación) |
| SAST (Semgrep) | hallazgos **nuevos** de severidad ERROR | `--baseline-commit` = SHA base del PR (sin archivo) |
| SCA (Grype) | CRITICAL **con corrección disponible** (`--fail-on critical --only-fixed`) | `.grype.yaml` (ignores con razón) + VEX `security/vex/nodegoat.openvex.json` |
| Licencias (Grant) | licencias GPL, AGPL o SSPL en dependencias de runtime | `.grant.yaml` (excepciones con razón) |
| IaC (Checkov) | cualquier check fallido que no esté en la lista de avisos | `.checkov.yaml` (`skip-check` = deuda con plan; `soft-fail-on` = buenas prácticas menores) |
| Imagen (Trivy) | HIGH o CRITICAL **con corrección** en paquetes del SO de la imagen | `.trivyignore.yaml` (con `statement`) + el mismo VEX |
| DAST (ZAP baseline) | alertas con acción FAIL en `.zap/rules.tsv` (`-I`: los WARN no bloquean) | `.zap/rules.tsv` (WARN o IGNORE con justificación) |

La línea base se **calibra** con la salida real del primer run del PR G1 contra `main` sin tocar. Nunca se escribe a mano a partir de suposiciones.

Cada PR de corrección hace dos cosas: corrige el código y **quita su entrada** de la línea base (o, en ZAP, pasa la regla de WARN a FAIL). Así el gate mismo demuestra el antes y el después, y la regresión queda bloqueada.

La línea base nunca crece sin una justificación revisada en el PR.

## Por qué
- `main` queda en verde y entregable después de cada PR, sin debilitar ningún gate.
- Un PR que introduce algo nuevo (un secreto, un `eval` sobre datos del request, una dependencia con un CRITICAL corregible, un `USER root`, quitar una cabecera de seguridad) falla de verdad. Lo demuestran los PR de evidencia del grupo G16.
- Cada excepción es visible, está justificada y apunta al PR o al motivo que la resuelve. Eso es la "política justificada" que pide la rúbrica.

## Alternativas descartadas
- Umbrales altos para que todo pase (por ejemplo, solo CRITICAL sin fix): es un gate decorativo, y la rúbrica lo califica como "controles solo informativos".
- Marcar los gates como informativos y endurecerlos después: si el plazo vence a mitad de camino, `main` se queda sin gates reales.
- Anotaciones `// nosemgrep` en el código de la app: ensucian decenas de líneas de una app de entrenamiento. `--baseline-commit` hace lo mismo sin tocar el código.
- Gitleaks en modo `git` sobre todo el historial: la llave de demo de 2016 sigue en el historial aunque se borre del árbol. Reescribir la historia de un fork público es destructivo y rompe los enlaces a los PR de evidencia.

## Consecuencias
- Semgrep necesita `fetch-depth: 0` para tener disponible el commit base.
- Gitleaks en modo `dir` no ve un secreto que se agregó y se borró dentro del mismo PR. Esta limitación queda escrita en `security/politica-de-bloqueo.md`, y se compensa con el secret scanning y la push protection de GitHub (pendiente manual del usuario).
- Grype y Trivy pueden reportar la misma librería. El gate de Trivy se limita a paquetes del SO (`--pkg-types os`) para no bloquear dos veces por lo mismo; las librerías npm las bloquea Grype. El reporte completo de Trivy (todos los tipos) se publica como artefacto.
- Los archivos de línea base son propiedad de un grupo cada uno, para evitar conflictos de merge entre PR paralelos (ver el spec).
