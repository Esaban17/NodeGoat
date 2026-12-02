# Publicación a Dependency-Track y DefectDojo: instancias locales y job condicional en CI

- **Estado**: Aceptada
- **Fecha**: 2026-12-02
- **Feature / PR**: ssdlc-nodegoat · (PR del grupo G1)
- **Decidió**: usuario

## Contexto
El enunciado pide publicar el SBOM en Dependency-Track (DT) y los hallazgos en DefectDojo (DD). El enunciado también prohíbe exponer servicios del equipo. Las instancias de clase corren en Docker en la máquina del usuario:
- DT 5.2.1: proyecto compose `dependency-track`, frontend en 127.0.0.1:8081, apiserver sin puerto publicado.
- DD: proyecto compose `django-defectdojo`, nginx en 8090/8443. Al escribir este ADR no estaba levantado.

Un runner de GitHub no alcanza esas instancias.

## Decisión
- Se reutilizan las instancias locales que ya existen y no se crea un docker-compose nuevo para DT ni para DD.
- El repo trae un solo script, `security/scripts/publicar.sh`. Lee `DT_URL`, `DT_API_KEY`, `DD_URL` y `DD_TOKEN` del entorno y sube el SBOM a DT (`/api/v1/bom`) y cada reporte a DD (`/api/v2/import-scan/`).
- En CI, el job `publicacion` corre siempre:
  - Descarga los artefactos de todas las etapas.
  - Ejecuta la subida a DT solo si existen `DT_URL` y `DT_API_KEY`, y la de DD solo si existen `DD_URL` y `DD_TOKEN`.
  - Si faltan, deja constancia en el resumen del job y termina en verde.
- Los reportes y el SBOM siempre se suben como artefactos, en cada job.
- La publicación real a DT y DD se hace en local: el usuario descarga los artefactos con `gh run download` y ejecuta el mismo script.

## Por qué
- Cumple la etapa 6 (publicación) sin exponer servicios a Internet.
- Si algún día las instancias son alcanzables, basta con configurar los secretos; no hay que cambiar el pipeline.
- Un solo script, usado igual en local y en CI, es fácil de explicar en la defensa.

## Alternativas descartadas
- Exponer DT y DD con un túnel (ngrok, cloudflared): lo prohíbe el enunciado y añade una superficie de ataque.
- Levantar DT o DD dentro del runner en cada PR: tarda minutos, DT necesita unos 4.5 GB de RAM y las instancias se pierden al terminar el job.
- Un docker-compose propio para DT y DD: duplica las instancias que ya existen.

## Consecuencias
- En GitHub el job `publicacion` casi siempre reporta "omitido". La evidencia de DT y DD son las capturas locales, que son pendientes manuales del usuario.
- `secrets` no se puede usar en el `if` de un job. Los secretos se pasan a `env` del job y el `if` va en cada step (`env.DT_URL != ''`).
- Hay que confirmar a qué URL responde la API de DT 5.2.1, porque el apiserver no publica puerto (ver preguntas abiertas del spec).
