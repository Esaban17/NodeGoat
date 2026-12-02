#!/usr/bin/env python3
"""Arma el markdown del documento técnico a partir de los documentos de security/.
Uso: armar.py <raíz-del-repo> [--borrador]   (escribe el markdown combinado en la salida estándar)
El contenido no se duplica: cada sección toma las partes indicadas en PLAN de su archivo fuente.
Lo que se omite por espacio (15 a 25 páginas) queda referido al archivo completo del repositorio."""
import os
import re
import sys

raiz = sys.argv[1]
borrador = "--borrador" in sys.argv
S = os.path.join(raiz, "security")

# (título de la sección, [(archivo, secciones "## " a incluir o None = todas, subsecciones "### " a omitir)], capturas)
PLAN = [
    ("2. Diagnóstico de madurez inicial",
     [("madurez.md", ["Cómo se evaluó", "Resultado", "Prácticas: nivel actual, objetivo y evidencia"], [])], []),
    ("3. Diseño: arquitectura, DFD, clasificación de datos y requisitos ASVS",
     [("diseño/diseño.md", ["Arquitectura", "DFD", "Clasificación de datos", "Requisitos ASVS"],
       ["Superficie HTTP", "Cómo se regenera"])], []),
    ("4. Modelo de amenazas y matriz de trazabilidad",
     [("threat-model/amenazas.md", ["Criterios de calificación", "Resumen", "Tabla de amenazas", "Matriz de trazabilidad"], [])],
     [("threat-dragon.png", "Modelo abierto en OWASP Threat Dragon")]),
    ("5. Pipeline: arquitectura, herramientas elegidas y justificación, política de bloqueo",
     [("pipeline.md", ["Jobs y dependencias", "Herramientas, versiones confirmadas y por qué"], ["Ajustes respecto"]),
      # las excepciones vigentes van resumidas en la sección 7 (remediación) para no repetir la tabla
      ("politica-de-bloqueo.md", ["Gates por herramienta", "Runs \"antes\""], [])],
     [("proteccion-rama.png", "Protección de la rama main con los checks requeridos"),
      ("gate-bloqueado.png", "Pull request de evidencia bloqueado por los gates")]),
    ("6. Resultados por herramienta (SAST, SCA, IaC, DAST) y priorización",
     [("resultados.md", None, [])],
     [("vscode-semgrep.png", "Hallazgo de Semgrep en VS Code"),
      ("dt-proyecto.png", "SBOM publicado en Dependency-Track"),
      ("dt-politica.png", "Política configurada en Dependency-Track")]),
    ("7. Remediación: los 5 hallazgos corregidos con evidencia, y excepciones documentadas",
     [("remediacion.md", None, [])],
     [("defectdojo.png", "Hallazgos centralizados en DefectDojo")]),
    ("8. Plan de pentest", [("pentest-plan.md", None, [])], []),
    ("9. Madurez final, lecciones aprendidas y próximos pasos",
     [("madurez.md", ["Después: madurez final y comparación"], []), ("informe/09-cierre.md", None, [])], []),
]


def leer(rel):
    p = os.path.join(S, rel)
    if not os.path.exists(p):
        if borrador:
            return None
        sys.exit(f"falta la fuente obligatoria security/{rel} (use --borrador para generar sin ella)")
    return open(p, encoding="utf-8").read()


def secciones(texto):
    """Divide por encabezados de nivel 2 fuera de bloques de código: [(título, cuerpo)]; la intro va con título ''."""
    partes, titulo, buf, en_codigo = [], "", [], False
    for l in texto.split("\n"):
        if l.startswith("```"):
            en_codigo = not en_codigo
        if not en_codigo and l.startswith("## "):
            partes.append((titulo, "\n".join(buf))); titulo, buf = l[3:].strip(), []
        elif not en_codigo and l.startswith("# "):
            continue  # el título del archivo se reemplaza por el de la sección
        else:
            buf.append(l)
    partes.append((titulo, "\n".join(buf)))
    return partes


def quitar_subsecciones(cuerpo, omitir):
    out, saltar = [], False
    for l in cuerpo.split("\n"):
        if l.startswith("### "):
            saltar = any(l[4:].startswith(o) for o in omitir)
        if not saltar:
            out.append(l)
    return "\n".join(out)


def sin_tablas(cuerpo, subsecciones):
    """Quita las tablas de las subsecciones indicadas (el PDF conserva su texto y sus figuras)."""
    out, quitar = [], False
    for l in cuerpo.split("\n"):
        if l.startswith("### "):
            quitar = any(l[4:].startswith(x) for x in subsecciones)
        if not (quitar and l.startswith("|")):
            out.append(l)
    return "\n".join(out)


def tabla_compacta(cuerpo, columnas):
    """Deja solo las primeras `columnas` columnas de las tablas (la tabla de prácticas de SAMM es muy ancha)."""
    out = []
    for l in cuerpo.split("\n"):
        if l.startswith("|"):
            c = l.strip().strip("|").split("|")
            l = "|" + "|".join(c[:columnas]) + "|"
        out.append(l)
    return "\n".join(out)


def adaptar(cuerpo, rel):
    base = os.path.dirname(rel)
    # imágenes relativas -> ruta desde la raíz del repo
    cuerpo = re.sub(r"!\[([^\]]*)\]\((?!https?://)([^)]+)\)",
                    lambda m: f"![{m.group(1)}](security/{os.path.normpath(os.path.join(base, m.group(2)))})", cuerpo)
    # enlaces relativos entre documentos -> solo el texto (no funcionan dentro del PDF)
    cuerpo = re.sub(r"(?<!!)\[([^\]]+)\]\((?!https?://|#)([^)]+)\)", r"\1", cuerpo)
    # baja un nivel los encabezados (el nivel 1 es el título de la sección)
    return re.sub(r"^(#{2,5}) ", lambda m: "#" + m.group(1) + " ", cuerpo, flags=re.M)


def captura(nombre, pie):
    rel = f"security/capturas/{nombre}"
    if os.path.exists(os.path.join(raiz, rel)):
        return f'<img class="captura" src="{rel}" alt="{pie}" title="{pie}">'
    return f'\n<div class="pendiente">PENDIENTE: captura <code>{rel}</code> — {pie}</div>\n'


out = [leer("informe/01-portada-resumen.md") or ""]
for titulo, fuentes, capturas in PLAN:
    out.append(f"\n# {titulo}\n")
    for rel, incluir, omitir in fuentes:
        texto = leer(rel)
        if texto is None:
            out.append(f'\n<div class="pendiente">PENDIENTE: <code>security/{rel}</code></div>\n'); continue
        omitidas, partes = [], secciones(texto)
        # una sección renombrada en la fuente no puede desaparecer del PDF sin aviso
        faltan = [i for i in incluir or [] if not any(t.startswith(i) for t, _ in partes)]
        faltan += [o for o in omitir if not any(l[4:].startswith(o) for l in texto.split("\n") if l.startswith("### "))]
        if faltan and not borrador:
            sys.exit(f"security/{rel}: no existen las secciones {faltan} que pide PLAN (use --borrador para omitirlas)")
        for t, cuerpo in partes:
            if not t:
                continue  # la introducción de cada archivo repite su título y contexto
            if incluir is not None and not any(t.startswith(i) for i in incluir):
                omitidas.append(t); continue
            cuerpo = quitar_subsecciones(cuerpo, omitir)
            if rel == "diseño/diseño.md" and t == "DFD":
                cuerpo = sin_tablas(cuerpo, ["Nivel 0", "Nivel 1"])
                cuerpo += "\n\nLas tablas de elementos y de flujos de cada nivel están en `security/diseño/diseño.md`.\n"
            if t.startswith("Prácticas: nivel actual"):
                cuerpo = tabla_compacta(cuerpo, 4)
                cuerpo += "\n\nLa evidencia de cada respuesta, práctica por práctica, está en `security/madurez.md`.\n"
            out.append(f"\n## {t}\n" + adaptar(cuerpo, rel))
        if omitidas or omitir:
            out.append(f"\n*El documento completo está en `security/{rel}`.*\n")
    for nombre, pie in capturas:
        out.append(captura(nombre, pie))
sys.stdout.write("\n".join(out) + "\n")
