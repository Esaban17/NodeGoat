# Herramientas por etapa del pipeline, ejecutadas como imágenes Docker fijadas por digest

- **Estado**: Aceptada
- **Fecha**: 2026-12-02
- **Feature / PR**: ssdlc-nodegoat · (PR G1)
- **Decidió**: flujo (spec aprobado)
- **Reemplazada en parte**: el gate de licencias (Grant) usa lista permitida, ver [licencias-lista-permitida-grant](./2026-12-02-licencias-lista-permitida-grant.md).

## Contexto
El enunciado exige 7 etapas: secretos, SAST con SARIF, SCA con SBOM CycloneDX, vulnerabilidades y licencias, build, IaC e imagen, DAST con ZAP baseline, y publicación. También exige que las acciones de terceros estén fijadas (punto extra si es por SHA). El material de clase usa Gitleaks, Semgrep (`p/default` + `p/owasp-top-ten`, `--error`), Syft + Grype (`--fail-on`), Checkov, Trivy y ZAP con `rules.tsv` y el Automation Framework.

En la máquina local no hay ninguna de estas herramientas instaladas, pero sí Docker. La red local pasa por Zscaler con inspección TLS.

## Decisión
| Etapa | Herramienta | Forma de ejecución |
|---|---|---|
| Secretos | Gitleaks 8 (`gitleaks dir`) | imagen `ghcr.io/gitleaks/gitleaks` por digest |
| SAST | Semgrep (`p/default`, `p/owasp-top-ten`, reglas propias en `.semgrep/`), SARIF | imagen `semgrep/semgrep` por digest |
| SCA – SBOM | Syft → CycloneDX JSON | imagen `anchore/syft` por digest |
| SCA – vulnerabilidades | Grype sobre el SBOM, con VEX OpenVEX | imagen `anchore/grype` por digest |
| SCA – licencias | Grant sobre el mismo SBOM | imagen `anchore/grant` por digest |
| Build | `docker build -f infra/Dockerfile` + `docker save` como artefacto | runner |
| IaC + imagen | Checkov sobre `infra/` + Trivy sobre la imagen (`--input` tar) | imágenes `bridgecrew/checkov` y `aquasec/trivy` por digest |
| DAST | ZAP baseline (`.zap/rules.tsv`) + ZAP Automation Framework autenticado (`.zap/plan.yaml`) | imagen `ghcr.io/zaproxy/zaproxy:stable` por digest |
| Publicación | `security/scripts/publicar.sh` (curl) | runner |

Las únicas acciones de GitHub son las oficiales `actions/checkout`, `actions/upload-artifact`, `actions/download-artifact` y `actions/setup-node`, fijadas por SHA de commit. Los SHA y los digests se obtienen con `gh api` o `docker buildx imagetools inspect` en el momento de implementar. Está prohibido escribirlos de memoria.

## Por qué
- Son las herramientas de las clases 3 a 8, así que el catedrático espera ese formato y el equipo ya las usó.
- Syft, Grype y Grant comparten SBOM y proveedor: se genera un solo SBOM y se reutiliza para vulnerabilidades, licencias y Dependency-Track.
- Con una imagen fijada por digest, el comando es idéntico en local y en CI. Eso cumple "fijado por SHA" también para las herramientas, no solo para las acciones.
- Checkov escanea Dockerfile y Ansible con una sola herramienta. Trivy cubre la imagen, que es lo que pide el enunciado.
- Hay dos formas de ZAP: baseline, que es el gate exigido, y Automation Framework, para el escaneo autenticado (punto extra).

## Alternativas descartadas
- CodeQL: requiere el permiso `security-events: write` y no tiene modo local sencillo. Semgrep es lo que enseña el manual de clase.
- Acciones de marketplace (`gitleaks-action`, `anchore/scan-action`, `zaproxy/action-baseline`):
  - ocultan los flags del gate;
  - algunas piden permisos extra (comentar en PR, crear issues, y el repo tiene los issues desactivados);
  - gitleaks-action pide licencia en organizaciones.
- OSV-Scanner o Trivy para SCA: Grype comparte SBOM con Syft y es el ejemplo de clase.
- KICS: duplica lo que hace Checkov sin aportar más para Dockerfile y Ansible.
- Instalar las herramientas con pip o brew en local: no están instaladas y la CA de Zscaler complica cada instalador. Con Docker basta montar el bundle de CA.

## Consecuencias
- Cada job descarga imágenes; el pipeline tarda varios minutos más que con binarios en caché.
- En local, detrás de Zscaler, hay que montar el bundle de CA en los contenedores con `SSL_CERT_FILE`, `REQUESTS_CA_BUNDLE` y `NODE_EXTRA_CA_CERTS`. En GitHub no hace falta.
- Las reglas `p/default` y `p/owasp-top-ten` del registro de Semgrep cambian con el tiempo. Los conteos de SAST se citan siempre con la fecha y el SHA del run.
- Dependabot (ecosistemas `github-actions` y `docker`) mantiene al día los SHA y los digests.
- Desviación consciente de la regla "sin esperas ni reintentos": el job `dast` descarga la imagen de ZAP en un paso propio con hasta 3 intentos y 15 s de espera, porque en un run el registro falló al servirla y ZAP no llegó a ejecutarse. No reintenta ninguna comprobación: solo baja la imagen fijada por digest antes de los gates y sale con error si los 3 intentos fallan.
