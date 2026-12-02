# Grupos con parada de riesgo: aprobados para auto-merge; la configuración del repositorio la ejecuta el usuario

- **Estado**: Aceptada
- **Fecha**: 2026-12-02
- **Feature / PR**: ssdlc-nodegoat
- **Decidió**: usuario

## Contexto
El flujo de trabajo marca como `⚠ parada` los grupos que tocan secretos del CI, IaC o permisos. Esos grupos requieren aprobación del usuario y no se mergean solos. La entrega es hoy, y casi todo el proyecto (pipeline, Dockerfile, IaC, secretos) cae en esa categoría.

## Decisión
- Los grupos `⚠ parada` de `ssdlc-nodegoat` quedan aprobados de antemano. Se implementan y se mergean automáticamente cuando el CI está en verde y la revisión del spec los aprueba.
- Ningún agente ejecuta acciones de configuración del repositorio en GitHub:
  - `gh secret set`
  - protección de rama
  - permisos de Actions, Dependabot y secret scanning
  - colaboradores

  El spec deja los comandos exactos para que el usuario los corra.
- Terraform y Ansible solo se escriben y se escanean. Nunca se ejecuta `apply`, `ansible-playbook` ni ningún despliegue en la nube.

## Por qué
La aprobación por grupo bloquearía la entrega. El riesgo real está en las acciones con efectos fuera del código (configuración del repo, secretos, nube), y esas siguen en manos del usuario.

## Alternativas descartadas
- Pedir aprobación grupo por grupo: no cabe en el plazo.
- Dejar que los agentes configuren la protección de rama o los secretos: es justo lo que el hook `stop-points` y las reglas del usuario prohíben.

## Consecuencias
- El spec incluye una lista de pendientes manuales con comandos copiables.
- Cuando se activa la protección de rama con revisión obligatoria, los PR posteriores necesitan la aprobación del otro integrante. Por eso la protección se activa después de mergear los PR de contenido.
