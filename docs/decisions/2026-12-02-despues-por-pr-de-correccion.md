# El «después» de cada herramienta es el run del PR que corrige su hallazgo, no un único run final

- **Estado**: Aceptada
- **Fecha**: 2026-12-02
- **Feature / PR**: ssdlc-nodegoat · (PR de cierre, G14)
- **Decidió**: implementación (desviación reportada)

## Contexto
El spec (G14, tarea 1) pedía bajar a `security/reportes/despues/` los artefactos del último run en verde de un PR basado en el HEAD de `main`: un solo run para todas las herramientas.

Las 5 correcciones se mergearon en PR separados (#2 a #6), cada uno con su run en verde. Un único run final mezcla el efecto de las cinco: por ejemplo, el total de Semgrep baja por el PR #3, baja otra vez por el #4 y el #6, y sube por el #2 (una regla nueva sobre `dependabot.yml`).

## Decisión
- El «después» de cada herramienta es el último run en verde del PR que corrige el hallazgo de esa herramienta. El reporte se versiona con el número del PR como prefijo (`pr2-…` a `pr6-…`), y `resultados.md` y `remediacion.md` citan el run y el SHA.
- El escaneo activo de ZAP es local y sobre el árbol con las 5 correcciones (`zap-full.json`, `zap-full.html` y `zap-full-resumen.txt`).
- Los conteos del árbol integrado salen del run del PR de cierre y van en su descripción, sección «Antes / Después». No se versionan como reportes.

## Por qué
- Aísla el efecto de cada corrección: el antes y el después de un hallazgo se comparan con una sola variable cambiada.
- Cada cifra se traza a un run concreto y a un archivo versionado, que es lo que exige el criterio G14-AC1.
- El run del PR de cierre no existe hasta abrirlo; esperar a ese run para escribir los documentos obligaría a un segundo ciclo de commits y revisión.

## Alternativas descartadas
- Un único run final para todo: no permite atribuir un cambio de conteo a una corrección.
- Versionar las dos series (por PR y final): duplica unos 3 MB de reportes para cifras que ya quedan en la descripción del PR.

## Consecuencias
- Las cifras «después» de distintos PR no se suman; `resultados.md` lo advierte.
- El «27 / 7» de Semgrep es el estado tras el PR #3, no el del árbol final.
- El SBOM versionado (`security/sbom/nodegoat.cdx.json`) sí es del árbol integrado: 130 componentes.
