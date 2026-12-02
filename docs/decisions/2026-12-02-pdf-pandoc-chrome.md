# Documento técnico PDF generado desde los markdown de `security/` con pandoc y Chrome headless

- **Estado**: Aceptada; los pasos 1 y 2 quedan reemplazados por [2026-12-02-pdf-armador-python.md](./2026-12-02-pdf-armador-python.md)
- **Fecha**: 2026-12-02
- **Feature / PR**: ssdlc-nodegoat · (PR G15)
- **Decidió**: flujo (spec aprobado)

## Contexto
El enunciado pide un PDF de 15 a 25 páginas con 9 secciones fijas, y el usuario quiere que se genere desde los markdown del repo con un script reproducible.

El repo de referencia del mismo equipo (`Esaban17/eventosu-threat-model`, carpeta `tools/`) genera el HTML con Python y lo imprime con Chrome headless (`--print-to-pdf`). En esta máquina están pandoc, Google Chrome y Python 3.9. No están graphviz, wkhtmltopdf ni weasyprint.

## Decisión
`security/scripts/generar-pdf.sh` hace lo siguiente:
1. Concatena, en un orden fijo, los markdown que corresponden a las 9 secciones.
2. Los convierte a HTML con pandoc (`-f gfm -t html5 --standalone --css security/informe/estilo.css`), con un filtro Lua (`security/informe/pendientes.lua`). Ese filtro reemplaza cada imagen inexistente por un recuadro visible "PENDIENTE: captura <archivo>".
3. Imprime el HTML a `security/informe/informe.pdf` con Chrome headless (`--headless=new --no-pdf-header-footer --print-to-pdf`).
4. Comprueba con `pdfinfo` que el PDF tiene entre 15 y 25 páginas. Si no, termina con error.

Los diagramas (DFD, arquitectura) son SVG generados desde el modelo de Threat Dragon con el renderizador adaptado del repo de referencia. pandoc los incrusta y Chrome los imprime, sin pasar por PNG.

## Por qué
- Reutiliza un método que el equipo ya usó y puede explicar.
- Los markdown de `security/` son la única fuente: el PDF no puede contradecir al repo.
- Con el marcador de capturas pendientes, el PDF se puede generar ya y regenerar al final, cuando el usuario agregue las capturas.

## Alternativas descartadas
- LaTeX (`pandoc -t pdf`): no hay TeX instalado.
- Escribir el documento en Word o Google Docs: se desincroniza del repo y no es reproducible.
- Generar el PDF en CI: no aporta a la rúbrica y añade dependencias al pipeline.

## Consecuencias
- El script depende de pandoc y Chrome locales. Las rutas de Chrome se resuelven como en el repo de referencia (variable `CHROME`).
- El PDF generado se versiona en `security/informe/informe.pdf`. Hay que regenerarlo y commitearlo después de agregar las capturas.
