# El PDF se arma con un script de Python (`armar.py`) en lugar de concatenar los markdown y filtrar con Lua

- **Estado**: Aceptada
- **Fecha**: 2026-12-02
- **Feature / PR**: ssdlc-nodegoat · (PR de cierre, G15)
- **Decidió**: implementación (desviación reportada)

## Contexto
El ADR [`pdf-pandoc-chrome`](./2026-12-02-pdf-pandoc-chrome.md) y el spec (G15, tareas 4 y 5) pedían concatenar los markdown completos de `security/`, convertirlos con `pandoc -f gfm` y usar un filtro Lua (`security/informe/pendientes.lua`) que cambiara cada imagen inexistente por un recuadro "PENDIENTE".

Al implementarlo aparecieron dos problemas:
- Los documentos completos no caben en 15 a 25 páginas: solo `madurez.md`, `pentest-plan.md` y `amenazas.md` ya pasan del límite con sus tablas anchas.
- Las capturas (`security/capturas/*.png`) no están referenciadas como imágenes en los markdown fuente, así que un filtro sobre imágenes inexistentes no tendría nada que reemplazar.

## Decisión
Este ADR reemplaza los pasos 1 y 2 de `pdf-pandoc-chrome`; el resto (pandoc → Chrome headless → `pdfinfo`, PDF versionado) sigue vigente.

- `security/informe/armar.py` arma el markdown del informe: de cada fuente toma solo las secciones `##` listadas en su `PLAN`, compacta la tabla de prácticas de SAMM, quita las tablas de elementos del DFD y baja un nivel los encabezados. Lo omitido queda referido con la ruta del archivo completo.
- El mismo script inserta las capturas de cada sección. Si el archivo no existe, escribe el recuadro "PENDIENTE: captura `<ruta>`".
- No existe `pendientes.lua`. pandoc lee `markdown+pipe_tables+raw_html-implicit_figures` en vez de `gfm`, para que los recuadros y las imágenes en HTML pasen tal cual.
- Sin `--borrador`, el script falla si falta una fuente obligatoria o si el PDF no tiene entre 15 y 25 páginas.

## Por qué
- El límite de páginas obliga a seleccionar contenido, y esa selección no se puede hacer con un filtro de imágenes.
- Los markdown de `security/` siguen siendo la única fuente: el informe no copia texto, solo elige secciones.
- Un solo script cubre selección y capturas; Python 3 ya era requisito del repo (renderizador del modelo de amenazas).

## Alternativas descartadas
- Mantener el filtro Lua y añadir las capturas como imágenes en los markdown: en GitHub se verían como imágenes rotas hasta que el usuario las agregue, y no resuelve el límite de páginas.
- Escribir a mano una versión resumida de cada documento para el PDF: duplica contenido y se desincroniza del repo.

## Consecuencias
- Si se renombra una sección `##` de un documento fuente, hay que actualizar el `PLAN` de `armar.py`; si no, esa sección deja de salir en el PDF.
- El PDF es un resumen: el detalle (evidencia por práctica de SAMM, tablas de flujos del DFD) se consulta en el repo.
- Al agregar las capturas hay que regenerar y volver a commitear el PDF (pendiente manual P12).
