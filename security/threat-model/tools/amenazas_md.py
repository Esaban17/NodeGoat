# -*- coding: utf-8 -*-
"""Genera security/threat-model/amenazas.md desde tools/data.py (y el JSON ya regenerado).
Uso: python3 -B tools/amenazas_md.py <raiz-del-repo>   (escribe <raiz>/security/threat-model/amenazas.md)
Lo llama tools/generar.sh después de dfd.py: las tablas nunca se editan a mano."""
import json
import os
import re
import sys

root = sys.argv[1]
tools = os.path.join(root, "security", "threat-model", "tools")
sys.path.insert(0, tools)
import data  # noqa: E402
import dfd  # noqa: E402

A = data.AMENAZAS
model = json.load(open(os.path.join(root, "security", "threat-model", "nodegoat.json"), encoding="utf-8"))
tj = {}
for d in model["detail"]["diagrams"]:
    for c in d["cells"]:
        for t in (c.get("data", {}).get("threats") or []):
            tj[t["number"]] = t

# --- Los ID de ASVS tienen que existir en la tabla de diseño.md
dis = open(os.path.join(root, "security", "diseño", "diseño.md"), encoding="utf-8").read()
asvs_diseno = set(re.findall(r"^\| (V\d+\.\d+\.\d+) \|", dis, flags=re.M))
usados = {v for a in A for v in a["asvs"]}
faltan = usados - asvs_diseno
assert not faltan, f"ASVS que no están en la tabla de diseño.md: {faltan}"
print(f"ASVS en diseño.md: {len(asvs_diseno)}; usados por las amenazas: {len(usados)}")

TEMA = {
    "V2.2.1": "anti-automatización", "V2.4.1": "almacenamiento de contraseñas", "V2.10.4": "secretos fuera del código",
    "V3.2.1": "sesión nueva al autenticar", "V3.4.3": "cookie SameSite", "V4.1.3": "privilegios mínimos",
    "V4.2.1": "IDOR", "V4.2.2": "anti-CSRF", "V5.1.5": "redirecciones con lista de permitidos", "V5.2.4": "sin eval",
    "V5.3.3": "escape de salida", "V5.3.4": "inyección en la base", "V6.1.1": "PII cifrada en reposo",
    "V7.1.1": "sin credenciales en logs", "V7.1.3": "eventos de seguridad en logs", "V7.3.1": "sin inyección en logs",
    "V7.4.1": "errores genéricos", "V9.1.1": "TLS", "V12.6.1": "SSRF y lista de destinos",
    "V14.2.1": "componentes actualizados", "V14.3.3": "sin versión en cabeceras", "V14.4.4": "nosniff",
    "V14.4.7": "anti-framing",
}
assert usados <= set(TEMA), usados - set(TEMA)

NOMBRE = {"EMP": "Empleado", "ADM": "Administrador", "SES": "Sesión y autenticación", "BIZ": "Módulos de negocio",
          "RES": "Research proxy", "SWG": "Motor Swig", "MEM": "MemoryStore", "DB": "MongoDB",
          "EXT": "Sitio externo", "KHA": "Khan Academy"}
FLUJOS = {f["k"]: f for f in dfd.L1_FLOWS}
STRIDE = [("Spoofing", "S", "Suplantación"), ("Tampering", "T", "Manipulación"), ("Repudiation", "R", "Repudio"),
          ("Information disclosure", "I", "Divulgación de información"), ("Denial of service", "D", "Denegación de servicio"),
          ("Elevation of privilege", "E", "Elevación de privilegios")]
LETRA = {n: l for n, l, _ in STRIDE}


def comp(k):
    if k in FLUJOS:
        f = FLUJOS[k]
        return f'{k} · {f["src"]}{"↔" if f["bidir"] else "→"}{f["dst"]}' + (f' · {f["tb"]}' if f["tb"] else "")
    return f"{k} · {NOMBRE[k]}"


def md(s):
    """Texto de data.py -> celda de tabla: sin tuberías y con $ solo dentro de código."""
    s = re.sub(r"(?<!`)\$where", "`$where`", s)
    assert "|" not in s and "<" not in s and ">" not in s, s
    return s


def celda_asvs(a):
    return ", ".join(f"{v} ({TEMA[v]})" for v in a["asvs"])


n = len(A)
por_stride = {nom: [a["id"] for a in A if a["stride"] == nom] for nom, _, _ in STRIDE}
prio = {}
for a in A:
    prio.setdefault(data.riesgo(a["impacto"], a["prob"]), []).append(a["id"])
corr = [a for a in A if a["traza"].startswith("corregida")]
base = [a for a in A if a["traza"] == "línea base"]
pent = [a for a in A if a["traza"] == "pentest"]
grupos = sorted({g for a in corr for g in re.findall(r"G\d+", a["traza"])}, key=lambda g: int(g[1:]))

o = []
w = o.append
w("# Modelo de amenazas STRIDE de NodeGoat (RetireEasy)\n")
w(f"Fase 2 del proyecto final de Ciberseguridad (Universidad Galileo). El modelo está en "
  f"`security/threat-model/nodegoat.json` (OWASP Threat Dragon v2) y tiene {n} amenazas colgadas de los elementos y "
  f"flujos del DFD de nivel 1 de `security/diseño/diseño.md`. Este archivo trae la tabla de amenazas y la matriz de "
  f"trazabilidad amenaza → requisito ASVS → control del pipeline → estado.\n")
w("**Cómo leerlo**\n")
w("- Las citas `archivo:línea` son del commit base `c5cb68a`, igual que en el diseño. Se comprueban con "
  "`git show c5cb68a:<ruta> | sed -n '<línea>p'`.")
w("- El requisito ASVS 4.0.3 es un ID de la tabla del diseño; entre paréntesis va el tema del requisito, y su texto "
  "completo está en esa tabla. El control es el job del pipeline (`secretos`, `sast`, `sca`, `iac`, `dast`) o la "
  "revisión manual y el pentest cuando ninguna herramienta lo detecta. «Esperado» significa que el detector se "
  "confirma en la calibración del pipeline (G1), igual que en el diseño.")
w("- En Threat Dragon todas las amenazas están en estado `Open`: el modelo describe el commit base, antes de las "
  "correcciones G4 a G8. El estado final de cada una es la columna Estado de la matriz.")
w("- La respuesta al riesgo de todas es Mitigar (va entre corchetes al inicio de la mitigación). Las que este proyecto "
  "no corrige lo dicen en su texto y en la columna Estado de la matriz.")
w("- Para abrir el modelo: Threat Dragon → «Open an existing threat model» → `nodegoat.json`. Cada amenaza lleva su "
  "ID en el título (`AM-01` … `AM-%02d`); los elementos con amenazas abiertas se ven en rojo, también en "
  "`security/diseño/img/dfd_nivel1.svg`. Se regenera con `bash security/threat-model/tools/generar.sh`; las "
  "amenazas viven en `security/threat-model/tools/data.py`. Este archivo también lo genera ese script desde "
  "`data.py`: no se edita a mano.\n" % n)

w("## Criterios de calificación\n")
w("La prioridad es impacto × probabilidad en una matriz 3×3: Crítico (9), Alto (6), Medio (3 o 4) y Bajo (1 o 2). "
  "Se califica la aplicación tal como la describe el DFD, expuesta a sus usuarios: que el proyecto la corra solo en "
  "local no baja la probabilidad.\n")
w("| Nivel | Impacto | Probabilidad |")
w("|---|---|---|")
w("| Alto / Alta | Ejecución de código en el servidor o en la base, lectura o cambio de datos de otros usuarios a "
  "escala, toma de cuentas privilegiadas o caída de la aplicación | Lo hace cualquier usuario, incluido uno recién "
  "registrado en `/signup` (público), con un navegador o curl |")
w("| Medio / Media | Afecta a un usuario o a una función, o expone datos no restringidos | Necesita una condición "
  "más: una víctima con sesión, una posición en la red o encadenar otra falla |")
w("| Bajo / Baja | Ayuda a otro ataque sin daño directo | Necesita acceso privilegiado o encadenar varias "
  "condiciones |\n")

w("## Resumen\n")
w("| STRIDE | Amenazas | IDs |")
w("|---|---|---|")
for nom, let, es in STRIDE:
    ids = por_stride[nom]
    w(f"| {let} {es} | {len(ids)} | {', '.join(ids)} |")
w(f"| Total | {n} | |\n")
orden = ["Crítico", "Alto", "Medio", "Bajo"]
w("Por prioridad: " + ", ".join(f"{len(prio.get(p, []))} {p.lower() if p != 'Crítico' else 'críticas'}"
                                 .replace(" alto", " altas").replace(" medio", " medias").replace(" bajo", " baja")
                                 for p in orden) + ".")
w(f"Por estado: {len(corr)} corregidas en {', '.join(grupos)}; {len(base)} en línea base; {len(pent)} en pentest.\n")

w("## Tabla de amenazas\n")
w("S suplantación, T manipulación, R repudio, I divulgación de información, D denegación de servicio, E elevación "
  "de privilegios. TB1 a TB3 son los límites de confianza del diseño y `AM-xx` el ID de la amenaza.\n")
w("| ID | STRIDE | Componente | Amenaza y evidencia | Mitigación (con requisito ASVS y control) | Impacto | Prob. | Prioridad |")
w("|---|---|---|---|---|---|---|---|")
for a in A:
    t = tj[int(a["id"].split("-")[1])]
    assert t["description"] == a["escenario"] and t["status"] == a["estado"]
    w(f'| {a["id"]} | {LETRA[a["stride"]]} | {comp(a["elem"])} | **{md(a["titulo"])}.** {md(t["description"])} | '
      f'{md(t["mitigation"])} | {a["impacto"]} | {a["prob"]} | {data.riesgo(a["impacto"], a["prob"])} |')
w("")

w("## Matriz de trazabilidad\n")
w("Amenaza → requisito ASVS → control del pipeline que lo verifica → estado. El estado es uno de tres:\n")
w("- **corregida en G#**: el PR de ese grupo corrige el hallazgo que origina la amenaza. El estado verificado, con los "
  "runs de antes y después, se documenta en security/remediacion.md.")
w("- **línea base**: la amenaza se conoce y no se corrige en este proyecto. Queda como excepción documentada en la "
  "línea base del pipeline o del diseño, y es caso del plan de pentest. Aquí están también las amenazas de H6, H7 y "
  "H8, cuyas correcciones (G10, G11 y G12 del plan) no se implementaron.")
w("- **pentest**: ninguna herramienta del pipeline la detecta; se verifica en el plan de pentest "
  "(security/pentest-plan.md).\n")
w("| ID | Amenaza | Requisito ASVS 4.0.3 | Control del pipeline que lo verifica | Hallazgo | Estado | Nota |")
w("|---|---|---|---|---|---|---|")
for a in A:
    w(f'| {a["id"]} | {md(a["titulo"])} | {celda_asvs(a)} | {md(a["verifica"])} | {a["hallazgo"] or "—"} | '
      f'{a["traza"]} | {md(a.get("nota", "")) or "—"} |')
w("")

w("## Hallazgos H1 a H8\n")
w("Cada hallazgo está trazado a la amenaza que lo origina. H1 a H5 se corrigieron (PR #2 a #6); H6, H7 y H8 no se "
  "corrigieron y no tienen grupo. «Parcial» indica que la corrección solo reduce otra amenaza que sigue abierta.\n")
w("| Hallazgo | Grupo | Debilidad | Amenazas |")
w("|---|---|---|---|")
H = [("H1", "G4", "Imagen base `node:12-alpine` sin soporte ni digest, sin HEALTHCHECK, con npm y yarn en runtime"),
     ("H2", "G5", "`eval` sobre `req.body` en las contribuciones"),
     ("H3", "G6", "Secretos embebidos: llave privada, `cookieSecret`, `cryptoKey` y `zapApiKey`"),
     ("H4", "G7", "Dependencia `forever`, sin uso, con una cadena de vulnerabilidades críticas"),
     ("H5", "G8", "Cabeceras de seguridad ausentes y cookie de sesión sin `SameSite`"),
     ("H6", None, "`$where` con el `threshold` interpolado en allocations"),
     ("H7", None, "Open redirect en `/learn`"),
     ("H8", None, "`marked@0.3.5` y críticos transitivos corregibles dentro de semver")]
cubiertos = set()
for h, g, que in H:
    ams = []
    for a in A:
        for hh in re.findall(r"H\d", a["hallazgo"]):
            if hh == h:
                ams.append(a["id"] + (" (parcial)" if "parcial" in a["hallazgo"] else ""))
                cubiertos.add(h)
    assert ams, f"{h} sin amenaza"
    # la amenaza completa tiene que apuntar al grupo del hallazgo
    for a in A:
        if g and h in re.findall(r"H\d", a["hallazgo"]) and "parcial" not in a["hallazgo"]:
            assert g in re.findall(r"G\d+", a["traza"]), (h, g, a["id"], a["traza"])
    # un hallazgo sin corregir no puede dejar una amenaza «corregida» solo por él
    if not g:
        for a in A:
            if re.findall(r"H\d", a["hallazgo"]) == [h]:
                assert not a["traza"].startswith("corregida"), (h, a["id"], a["traza"])
    w(f"| {h} | {g or '— (sin corregir)'} | {que} | {', '.join(ams)} |")
assert cubiertos == {h for h, _, _ in H}
w("")

w("## Alcance y límites\n")
w(f"- **Dentro del modelo:** los {len(dfd.L1_NODES)} elementos y los {len(dfd.L1_FLOWS)} flujos del nivel 1 del DFD, con sus tres límites de confianza. "
  "El host Docker, el runner de CI, el proxy corporativo y las instancias de Dependency-Track y DefectDojo quedan fuera, "
  "como en el diseño.")
w("- **Fuera del modelo por no tener fila ASVS en el diseño:** tres debilidades presentes en el código quedan para el "
  "pentest: la expresión regular con backtracking de `app/routes/profile.js:59` (ReDoS), la falta de autenticación en "
  "MongoDB (`docker-compose.yml:8`, `docker-compose.yml:13-17`) y la `MemoryStore` de sesiones, que no limita su "
  "tamaño mientras cada petición sin cookie crea una sesión (`server.js:84-85`).")
w("- **Detectores:** los que el diseño marca «esperado» se confirman en la calibración del pipeline; hasta entonces "
  "ninguna fila afirma que una herramienta ya los detectó.")

out = "\n".join(o) + "\n"
# $ fuera de código y otras trampas de pandoc/GFM
sin_codigo = re.sub(r"`[^`]*`", "", out)
assert "$" not in sin_codigo, [m for m in re.findall(r".{20}\$.{20}", sin_codigo)]
dest = sys.argv[2] if len(sys.argv) > 2 else os.path.join(root, "security", "threat-model", "amenazas.md")
open(dest, "w", encoding="utf-8").write(out)
print("escrito", dest, len(out), "bytes,", out.count("\n"), "líneas")
