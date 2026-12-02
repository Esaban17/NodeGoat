# Se entregan 5 correcciones (H1 a H5); G10 a G13 no se implementan

- **Estado**: Aceptada
- **Fecha**: 2026-12-02
- **Feature / PR**: ssdlc-nodegoat · (PR de cierre)
- **Decidió**: flujo (plazo de entrega)

## Contexto
El spec listó 8 hallazgos candidatos (H1 a H8) y un playbook de Ansible (G13), sabiendo que el enunciado exige 5 correcciones con evidencia. La entrega es el mismo día y cada corrección pasa por revisión, E2E local y las 7 etapas del pipeline.

Con los PR #2 a #6 mergeados ya hay 5 correcciones, una por tipo de herramienta: IaC (H1), SAST (H2), secretos (H3), SCA (H4) y DAST (H5).

## Decisión
- No se implementan G10 (inyección `$where`, H6), G11 (redirección abierta en `/learn`, H7), G12 (dependencias de runtime dentro de semver, H8) ni G13 (playbook de Ansible).
- H6, H7 y H8 quedan abiertos y documentados: en la matriz del modelo de amenazas pasan a «línea base», siguen en las líneas base del pipeline con su justificación, son casos del plan de pentest y encabezan los próximos pasos.
- Los archivos de línea base (`.grype.yaml`, `.zap/rules.tsv`, `.grant.yaml`) conservan el destino «G10», «G11» o «G12» en sus comentarios: nombran la corrección planificada, no una ya hecha.
- La infraestructura como código de la entrega es `infra/Dockerfile` e `infra/docker-compose.yml`. Checkov mantiene el framework `ansible` habilitado, sin playbooks que escanear.

## Por qué
- El enunciado pide 5 correcciones; las 3 restantes no suben la nota y sí arriesgan el plazo (G12 cambia el lockfile y puede romper el login).
- Dejar hallazgos reales abiertos y justificados muestra el mecanismo de excepciones y da casos «vigentes» al plan de pentest.
- docker-compose ya cumple la Fase 5 del enunciado; el playbook era un refuerzo.

## Alternativas descartadas
- Implementar G10 y G11 (cambios pequeños) antes del cierre: cada uno es un PR con revisión y CI, y obliga a rehacer resultados, remediación y PDF.
- Quitar H6 a H8 de los documentos: ocultaría deuda real que las herramientas siguen reportando.

## Consecuencias
- El escaneo activo de ZAP sigue reportando la redirección abierta (reglas 20019 y 10028) y el error 500 de `/allocations` (90022).
- Grype mantiene 4 excepciones críticas en `.grype.yaml`.
- Si más adelante se implementa alguno de estos grupos, su PR quita la excepción correspondiente y actualiza la matriz de amenazas.
