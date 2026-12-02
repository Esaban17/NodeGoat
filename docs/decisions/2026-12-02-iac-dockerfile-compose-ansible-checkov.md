# IaC: Dockerfile y docker-compose en `infra/`, playbook Ansible de endurecimiento, escaneados con Checkov

- **Estado**: Aceptada; el playbook de `infra/ansible/` (G13) no se implementó: ver [2026-12-02-alcance-cinco-correcciones.md](./2026-12-02-alcance-cinco-correcciones.md)
- **Fecha**: 2026-12-02
- **Feature / PR**: ssdlc-nodegoat · (PR G1, G4 y G13)
- **Decidió**: flujo (spec aprobado)

## Contexto
La Fase 5 pide cuatro cosas:
- un Dockerfile endurecido;
- la infraestructura de despliegue en "Terraform, Ansible o docker-compose/Kubernetes" (su ejemplo es un playbook de Ansible que instale y endurezca el servidor);
- escanear la IaC con Checkov, KICS o Trivy config;
- un reporte antes y después.

Terraform y Ansible solo se escriben y se escanean; no se despliegan. En la máquina hay Terraform 1.10 y no hay Ansible.

## Decisión
- `infra/Dockerfile` e `infra/docker-compose.yml`: se mueven desde la raíz en G1 sin cambios de contenido, para que el "antes" sea el original. Se endurecen en G4.
- `infra/ansible/` (G13, prioridad baja): un playbook que prepara un host Ubuntu con Docker y aplica endurecimiento básico de SSH y del firewall para correr el compose. Nunca se ejecuta.
- Escáner: Checkov sobre `infra/` (frameworks `dockerfile` y `ansible`) como gate. La imagen construida la escanea Trivy.

## Por qué
- El enunciado acepta docker-compose como infraestructura de despliegue, así que el mínimo para "Excelente" ya existe en el repo. El playbook refuerza la Fase 5 con el ejemplo literal del enunciado, sin depender de la nube.
- El antes y el después reales vienen del Dockerfile original de NodeGoat (`node:12-alpine`, sin HEALTHCHECK, con npm en runtime), no de archivos inseguros inventados.
- Checkov es la herramienta de la guía de clase para Dockerfile y Ansible. Una sola herramienta es una pieza menos que explicar.

## Alternativas descartadas
- Terraform para una VM en AWS: obliga a satisfacer decenas de checks de AWS que no aportan a la app, y a explicar un despliegue que nunca se hará.
- KICS o Trivy config como gate de IaC: duplican a Checkov.
- ansible-lint como gate adicional: es una herramienta más; queda como mejora futura.
- Kubernetes: no hay clúster y no aporta a la rúbrica.

## Consecuencias
- Checkov tiene pocas reglas para Ansible. Es normal que el playbook pase limpio; se documenta así.
- Al mover el Dockerfile a `infra/`, cambian los comandos del README y `package.json` (`start-infra`).
- Checkov no escanea docker-compose. Su endurecimiento (bind a 127.0.0.1, `no-new-privileges`, `cap_drop`, `read_only`) se verifica con la prueba E2E y por revisión.
