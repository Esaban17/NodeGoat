# -*- coding: utf-8 -*-
"""Renderiza a SVG los diagramas del modelo Threat Dragon (mismas coordenadas del JSON) y el diagrama de
arquitectura. Solo usa la biblioteca estándar: no hace falta graphviz ni un navegador.

Uso: python3 render.py <nodegoat.json> <carpeta-de-salida>
Escribe dfd_nivel0.svg, dfd_nivel1.svg y arquitectura.svg.
"""
import html
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dfd import LABEL_POS, uid  # noqa: E402

FONT = 'font-family="Helvetica, Arial, sans-serif"'
NODE_FS, LABEL_FS, ZONE_FS = 14, 11.5, 12.5
RED, GREY, ZONE_RED = "#d22", "#333", "#c0392b"


def esc(s):
    return html.escape(s, quote=True)


def wrap(text, width_px, fs, factor):
    """Parte `text` en líneas que quepan en width_px (ancho estimado por carácter = fs * factor)."""
    maxc = max(8, int(width_px / (fs * factor)))
    lines, cur = [], ""
    for word in text.split(" "):
        if cur and len(cur) + 1 + len(word) > maxc:
            lines.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    return lines + [cur]


def clip(cell, tx, ty):
    """Punto del borde del nodo en la dirección (tx, ty)."""
    x, y = cell["position"]["x"], cell["position"]["y"]
    w, h = cell["size"]["width"], cell["size"]["height"]
    cx, cy = x + w / 2, y + h / 2
    dx, dy = tx - cx, ty - cy
    if dx == 0 and dy == 0:
        return cx, cy
    if cell["shape"] == "process":
        r = min(w, h) / 2
        d = math.hypot(dx, dy)
        return cx + dx / d * r, cy + dy / d * r
    sx = (w / 2) / abs(dx) if dx else 1e9
    sy = (h / 2) / abs(dy) if dy else 1e9
    s = min(sx, sy)
    return cx + dx * s, cy + dy * s


def center(cell):
    return (cell["position"]["x"] + cell["size"]["width"] / 2, cell["position"]["y"] + cell["size"]["height"] / 2)


def text_block(cx, cy, text, size=NODE_FS, weight="normal", color="#222", anchor="middle", lh=1.25):
    lines = text.split("\n")
    y0 = cy - (len(lines) - 1) * size * lh / 2
    return "\n".join(
        f'<text x="{cx:.1f}" y="{y0 + i * size * lh:.1f}" font-size="{size}" font-weight="{weight}" '
        f'fill="{color}" text-anchor="{anchor}" dominant-baseline="middle">{esc(ln)}</text>'
        for i, ln in enumerate(lines))


def svg_open(minx, miny, w, h, title):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{minx:g} {miny:g} {w:g} {h:g}" '
            f'width="{w:g}" height="{h:g}" {FONT} role="img" aria-label="{esc(title)}">',
            f'<title>{esc(title)}</title>',
            '<defs>'
            f'<marker id="arrK" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{GREY}"/></marker>'
            f'<marker id="arrR" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{RED}"/></marker>'
            '</defs>',
            f'<rect x="{minx:g}" y="{miny:g}" width="{w:g}" height="{h:g}" fill="#fff"/>']


def legend(x, y):
    """Leyenda de símbolos con la esquina superior izquierda en (x, y); ocupa unos 170 × 125."""
    o = [f'<g transform="translate({x},{y})">',
         f'<text x="0" y="0" font-size="11" font-weight="bold" fill="#111">Leyenda</text>',
         f'<rect x="0" y="10" width="26" height="14" fill="#fff" stroke="{GREY}" stroke-width="1.5"/>',
         '<text x="34" y="18" font-size="10.5" fill="#222" dominant-baseline="middle">Actor externo</text>',
         f'<circle cx="13" cy="42" r="8" fill="#fff" stroke="{GREY}" stroke-width="1.5"/>',
         '<text x="34" y="42" font-size="10.5" fill="#222" dominant-baseline="middle">Proceso</text>',
         f'<line x1="0" y1="62" x2="26" y2="62" stroke="{GREY}" stroke-width="1.5"/>'
         f'<line x1="0" y1="72" x2="26" y2="72" stroke="{GREY}" stroke-width="1.5"/>',
         '<text x="34" y="67" font-size="10.5" fill="#222" dominant-baseline="middle">Almacén de datos</text>',
         f'<rect x="0" y="84" width="26" height="14" fill="#fdf6f6" stroke="{ZONE_RED}" stroke-width="1.5" '
         'stroke-dasharray="6 4" rx="3"/>',
         '<text x="34" y="91" font-size="10.5" fill="#222" dominant-baseline="middle">Límite de confianza</text>',
         f'<line x1="0" y1="112" x2="26" y2="112" stroke="{GREY}" stroke-width="1.3" marker-end="url(#arrK)"/>',
         '<text x="34" y="112" font-size="10.5" fill="#222" dominant-baseline="middle">Flujo de datos</text>',
         '</g>']
    return o


def render(diagram, title, labelpos=None, legend_at=None, pad=20):
    labelpos = labelpos or {}
    cells = diagram["cells"]
    by_id = {c["id"]: c for c in cells}
    xs, ys = [], []
    for c in cells:
        if "position" in c:
            xs += [c["position"]["x"], c["position"]["x"] + c["size"]["width"]]
            ys += [c["position"]["y"], c["position"]["y"] + c["size"]["height"]]
        for v in c.get("vertices", []):
            xs.append(v["x"])
            ys.append(v["y"])
    if legend_at:  # la leyenda también cuenta para el tamaño del lienzo
        xs += [legend_at[0], legend_at[0] + 170]
        ys += [legend_at[1] - 14, legend_at[1] + 118]
    minx, miny = min(xs) - pad, min(ys) - pad - 30
    W, H = max(xs) - minx + pad, max(ys) - miny + pad
    o = svg_open(minx, miny, W, H, title)
    o.append(f'<text x="{minx + pad}" y="{miny + 22}" font-size="16" font-weight="bold" fill="#111">{esc(title)}</text>')
    for c in cells:  # límites de confianza
        if c["shape"] != "trust-boundary-box":
            continue
        x, y, w, h = c["position"]["x"], c["position"]["y"], c["size"]["width"], c["size"]["height"]
        o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fdf6f6" stroke="{ZONE_RED}" '
                 f'stroke-width="1.5" stroke-dasharray="8 5" rx="4"/>')
        lines = wrap(c["attrs"]["label"]["text"], w - 16, ZONE_FS, 0.62)
        for i, ln in enumerate(lines):
            o.append(f'<text x="{x + 8}" y="{y + 15 + i * ZONE_FS * 1.25:.1f}" font-size="{ZONE_FS}" '
                     f'font-weight="bold" fill="{ZONE_RED}">{esc(ln)}</text>')
    labels = []
    for c in cells:  # flujos
        if c["shape"] != "flow":
            continue
        s, t = by_id[c["source"]["cell"]], by_id[c["target"]["cell"]]
        verts = [(v["x"], v["y"]) for v in c.get("vertices", [])]
        first = verts[0] if verts else center(t)
        last = verts[-1] if verts else center(s)
        pts = [clip(s, *first)] + verts + [clip(t, *last)]
        red = c["data"].get("hasOpenThreats")
        col, mk = (RED, "arrR") if red else (GREY, "arrK")
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        start = f' marker-start="url(#{mk})"' if c["data"].get("isBidirectional") else ""
        o.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{1.8 if red else 1.3}" '
                 f'stroke-linejoin="round" marker-end="url(#{mk})"{start}/>')
        segs = [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
        total = sum(math.dist(a, b) for a, b in segs)
        acc, mid = 0, pts[0]
        for a, b in segs:
            seg = math.dist(a, b)
            if acc + seg >= total / 2:
                f = (total / 2 - acc) / seg if seg else 0
                mid = (a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f)
                break
            acc += seg
        labels.append((labelpos.get(c["id"], mid), c["data"]["name"], red))
    for c in cells:  # nodos
        if c["shape"] not in ("process", "store", "actor"):
            continue
        x, y, w, h = c["position"]["x"], c["position"]["y"], c["size"]["width"], c["size"]["height"]
        red = c["data"].get("hasOpenThreats")
        col, sw = (RED, 2.5) if red else (GREY, 1.5)
        if c["shape"] == "process":
            o.append(f'<circle cx="{x + w / 2}" cy="{y + h / 2}" r="{min(w, h) / 2}" fill="#fff" '
                     f'stroke="{col}" stroke-width="{sw}"/>')
        elif c["shape"] == "store":
            o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fff"/>')
            o.append(f'<line x1="{x}" y1="{y}" x2="{x + w}" y2="{y}" stroke="{col}" stroke-width="{sw}"/>')
            o.append(f'<line x1="{x}" y1="{y + h}" x2="{x + w}" y2="{y + h}" stroke="{col}" stroke-width="{sw}"/>')
        else:
            o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fff" stroke="{col}" stroke-width="{sw}"/>')
        o.append(text_block(x + w / 2, y + h / 2, c["data"]["name"], weight="bold" if c["shape"] == "process" else "normal"))
    for (mx, my), name, red in labels:  # etiquetas encima de todo
        lines = name.split("\n")
        wmax = max(len(ln) for ln in lines) * LABEL_FS * 0.52 + 8
        hh = len(lines) * LABEL_FS * 1.25 + 5
        o.append(f'<rect x="{mx - wmax / 2:.1f}" y="{my - hh / 2:.1f}" width="{wmax:.1f}" height="{hh:.1f}" rx="3" '
                 f'fill="#fff" fill-opacity="0.94" stroke="{"#f2b8b8" if red else "#ccc"}" stroke-width="0.6"/>')
        o.append(text_block(mx, my, name, size=LABEL_FS, color="#7a1010" if red else "#222"))
    if legend_at:
        o += legend(*legend_at)
    o.append("</svg>")
    return "\n".join(o)


# ------------------------------------------------------------------ Arquitectura
def arquitectura():
    """Componentes y despliegue con docker compose (commit base c5cb68a). Las citas archivo:línea de cada
    elemento están en la tabla de componentes de security/diseño/diseño.md."""
    W, H = 1145, 710
    o = svg_open(0, 0, W, H, "Arquitectura y despliegue de NodeGoat")
    o.append('<text x="20" y="28" font-size="16" font-weight="bold" fill="#111">'
             'Arquitectura y despliegue de NodeGoat (docker compose, commit base c5cb68a)</text>')

    def box(x, y, w, h, fill="#fff", stroke=GREY, dash="", sw=1.5, rx=4):
        d = f' stroke-dasharray="{dash}"' if dash else ""
        o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" '
                 f'stroke-width="{sw}"{d}/>')

    def txt(x, y, text, size=12, weight="normal", color="#222", anchor="middle"):
        o.append(text_block(x, y, text, size=size, weight=weight, color=color, anchor=anchor))

    def arrow(pts, bidir=False):
        d = "M" + " L".join(f"{x},{y}" for x, y in pts)
        start = ' marker-start="url(#arrK)"' if bidir else ""
        o.append(f'<path d="{d}" fill="none" stroke="{GREY}" stroke-width="1.5" stroke-linejoin="round" '
                 f'marker-end="url(#arrK)"{start}/>')

    def tag(x, y, text):
        lines = text.split("\n")
        wmax = max(len(ln) for ln in lines) * LABEL_FS * 0.52 + 8
        hh = len(lines) * LABEL_FS * 1.25 + 5
        o.append(f'<rect x="{x - wmax / 2:.1f}" y="{y - hh / 2:.1f}" width="{wmax:.1f}" height="{hh:.1f}" rx="3" '
                 'fill="#fff" fill-opacity="0.94" stroke="#ccc" stroke-width="0.6"/>')
        txt(x, y, text, size=LABEL_FS)

    # Navegador del usuario
    box(20, 280, 200, 150, fill="#f4f7fb")
    txt(120, 305, "Navegador del usuario", weight="bold")
    txt(120, 365, "Empleado / Administrador\nHTML de Swig + JS de terceros\n(jQuery, Bootstrap, Morris)", size=11.5)

    # Host Docker
    box(270, 50, 670, 620, fill="#fafafa", stroke="#888", dash="10 5", rx=6)
    txt(285, 68, "Host Docker (máquina local o runner de CI) · docker compose", size=11.5, weight="bold",
        color="#555", anchor="start")

    # Contenedor web
    box(290, 90, 370, 560, fill="#fff", stroke=ZONE_RED, dash="8 5")
    txt(305, 108, "Contenedor web · servicio web", size=12, weight="bold", color=ZONE_RED, anchor="start")
    txt(475, 148, "node:12-alpine en dos etapas · USER node\nEXPOSE 4000 · publicado 4000:4000", size=11, color="#555")
    comps = [
        (190, 70, "server.js · Express 4.16.4\nbody-parser (JSON + urlencoded)\nexpress-session 1.15.6 · MemoryStore"),
        (275, 54, "app/routes · session, profile, contributions,\nbenefits, allocations, memos, research, tutorial"),
        (344, 54, "app/data · DAO sobre el driver mongodb 2.2.36\n(users, allocations, contributions, memos, counters)"),
        (413, 54, "Swig 1.4.2 + app/views (HTML)\nautoescape desactivado"),
        (482, 40, "app/assets · estáticos (Bootstrap, jQuery)"),
        (537, 54, "config/ · sin NODE_ENV → development\n(all.js, development.js)"),
    ]
    for y, h, t in comps:
        box(310, y, 330, h, fill="#f4f7fb")
        txt(475, y + h / 2, t, size=11)
    txt(475, 612, "Arranque: espera a mongo → node artifacts/db-reset.js → npm start", size=10.5, color="#555")
    txt(475, 630, "(db-reset.js vacía y vuelve a llenar la base en cada arranque)", size=10.5, color="#555")

    # Contenedor mongo
    box(730, 330, 200, 210, fill="#fff", stroke=ZONE_RED, dash="8 5")
    txt(745, 348, "Contenedor mongo", size=12, weight="bold", color=ZONE_RED, anchor="start")
    txt(830, 445, "mongo:4.4 · user mongodb\nexpose 27017 (solo red Docker)\nsin autenticación ni TLS\nbase nodegoat: users, allocations,\ncontributions, memos, counters\nsin volumen: datos efímeros", size=11)

    # Servicios externos
    box(965, 100, 160, 130, fill="#fff7e6")
    txt(1045, 165, "Sitio externo\n(finance.yahoo.com\npor defecto; el cliente\nelige la URL)", size=11)
    box(965, 520, 160, 70, fill="#fff7e6")
    txt(1045, 555, "Khan Academy\n(enlace Learning Resources)", size=11)

    # Flechas
    arrow([(220, 355), (290, 355)], bidir=True)
    tag(255, 322, "HTTP :4000\nsin TLS")
    arrow([(640, 371), (730, 371)], bidir=True)
    tag(695, 340, "MongoDB\nTCP 27017")
    arrow([(640, 302), (1045, 302), (1045, 230)])
    tag(830, 302, "needle GET url+symbol\nHTTP/HTTPS (research)")
    arrow([(120, 430), (120, 690), (1045, 690), (1045, 590)])
    tag(580, 690, "302 de /learn: lo sigue el navegador (HTTPS solo en el enlace del menú)")
    o.append("</svg>")
    return "\n".join(o)


if __name__ == "__main__":
    model = json.load(open(sys.argv[1], encoding="utf-8"))
    outdir = sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    legend_pos = {0: (840, 230), 1: (930, 385)}  # huecos libres de cada diagrama
    for i, d in enumerate(model["detail"]["diagrams"]):
        key = f"L{i}"
        lp = {uid(key, k): v for k, v in LABEL_POS[key].items()}
        svg = render(d, d["title"], labelpos=lp, legend_at=legend_pos.get(i))
        with open(os.path.join(outdir, f"dfd_nivel{i}.svg"), "w", encoding="utf-8") as fh:
            fh.write(svg + "\n")
    with open(os.path.join(outdir, "arquitectura.svg"), "w", encoding="utf-8") as fh:
        fh.write(arquitectura() + "\n")
    print("ok")
