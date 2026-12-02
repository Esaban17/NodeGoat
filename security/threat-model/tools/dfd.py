# -*- coding: utf-8 -*-
"""Define los DFD de NodeGoat (nivel 0 y nivel 1) y genera el modelo Threat Dragon v2.

Uso: python3 dfd.py <salida.json>   (lo invoca generar.sh)

Las rutas archivo:línea de las descripciones son del commit base c5cb68a. Se comprueban con
`git show c5cb68a:<ruta> | sed -n '<línea>p'`.
"""
import json
import sys
import uuid

from data import AMENAZAS, EQUIPO, TITULO, riesgo

NS = uuid.UUID("5c1f7b3e-8d2a-4e61-9b0c-3a7d4f2e6b18")


def uid(*parts):
    return str(uuid.uuid5(NS, "/".join(parts)))


# Nombres de los tres límites de confianza (los del diseño). Los usa también validate().
TB_NOMBRES = {
    "TB1": "Internet ↔ contenedor web",
    "TB2": "contenedor web ↔ contenedor mongo (red Docker)",
    "TB3": "contenedor web ↔ Internet saliente",
}

# ------------------------------------------------------------------ Nivel 0
L0_NODES = [
    # clave, tipo, nombre, x, y, w, h
    ("NG", "process", "NodeGoat\n(RetireEasy)", 420, 190, 180, 180),
    ("ADM", "actor", "Administrador", 30, 100, 170, 70),
    ("EMP", "actor", "Empleado\n(usuario)", 30, 390, 170, 70),
    ("EXT", "actor", "Sitio externo\n(research / needle)", 830, 100, 190, 70),
    ("KHA", "actor", "Khan Academy\n(/learn)", 830, 390, 190, 70),
]
L0_BOUNDS = [
    # clave, nombre, x, y, w, h
    ("B0", "Límite del sistema · contenedores web + mongo", 350, 130, 320, 320),
]
L0_FLOWS = [
    dict(k="G01", src="EMP", dst="NG", bidir=True, proto="HTTP", enc=False, pub=True,
         name="G01 Operaciones del empleado\nHTTP · formulario + cookie",
         desc="Login, perfil, contribuciones, allocations, memos y research (app/routes/index.js:33-76); "
              "la respuesta es HTML o un 302.",
         verts=[]),
    dict(k="G02", src="ADM", dst="NG", bidir=True, proto="HTTP", enc=False, pub=True,
         name="G02 Login y beneficios\nHTTP · formulario + cookie",
         desc="Login y GET/POST /benefits (app/routes/index.js:34,55-56).",
         verts=[]),
    dict(k="G03", src="NG", dst="EXT", bidir=True, proto="HTTP/HTTPS", enc=False, pub=True,
         name="G03 GET url+symbol ↔ cuerpo\nHTTP/HTTPS · needle",
         desc="needle.get(req.query.url + req.query.symbol) y el cuerpo se devuelve sin filtrar "
              "(app/routes/research.js:15-27).",
         verts=[]),
    dict(k="G04", src="EMP", dst="KHA", bidir=False, proto="HTTPS solo en el enlace del menú", enc=False, pub=True,
         name="G04 El navegador sigue el 302 de /learn\nHTTPS solo en el enlace del menú",
         desc="La app solo responde 302 con Location=req.query.url (app/routes/index.js:70-73); "
              "el servidor no contacta a Khan Academy, lo hace el navegador. El destino lo controla quien arma "
              "la URL (open redirect, AM-03): HTTPS solo está garantizado para el enlace del menú "
              "(app/views/layout.html:62).",
         verts=[(115, 540), (925, 540)]),
]

# ------------------------------------------------------------------ Nivel 1
L1_NODES = [
    # clave, tipo, nombre, x, y, w, h
    ("ADM", "actor", "Administrador", 25, 110, 150, 60),
    ("EMP", "actor", "Empleado\n(usuario)", 25, 330, 150, 60),
    ("SES", "process", "Sesión y\nautenticación", 410, 70, 130, 130),
    ("BIZ", "process", "Módulos de\nnegocio", 410, 300, 130, 130),
    ("RES", "process", "Research\nproxy", 410, 525, 130, 130),
    ("SWG", "process", "Motor\nSwig", 625, 195, 110, 110),
    ("MEM", "store", "MemoryStore\nde sesiones", 655, 50, 180, 60),
    ("DB", "store", "MongoDB\n(users, allocations,\ncontributions, memos,\ncounters)", 940, 200, 220, 100),
    ("EXT", "actor", "Sitio externo\n(research / needle)", 940, 575, 220, 64),
    ("KHA", "actor", "Khan Academy\n(/learn)", 940, 690, 220, 52),
]
L1_BOUNDS = [
    # clave, nombre, x, y, w, h
    ("B_CLI", "TB1 · " + TB_NOMBRES["TB1"], 10, 50, 190, 600),
    ("B_WEB", "Contenedor web · Node.js + Express (:4000)", 350, 20, 500, 650),
    ("B_MDB", "TB2 · " + TB_NOMBRES["TB2"], 910, 130, 280, 220),
    ("B_EXT", "TB3 · " + TB_NOMBRES["TB3"], 910, 525, 280, 135),
]
# Zona de cada nodo (clave de L1_BOUNDS) y límite de confianza que cruza cada par de zonas. Khan Academy
# queda fuera de toda caja ("INTERNET"): solo la contacta el navegador, así que no cruza ningún límite.
ZONA = {"EMP": "B_CLI", "ADM": "B_CLI", "SES": "B_WEB", "BIZ": "B_WEB", "RES": "B_WEB", "SWG": "B_WEB",
        "MEM": "B_WEB", "DB": "B_MDB", "EXT": "B_EXT", "KHA": "INTERNET"}
TB_DE_PAR = {frozenset(("B_CLI", "B_WEB")): "TB1", frozenset(("B_WEB", "B_MDB")): "TB2",
             frozenset(("B_WEB", "B_EXT")): "TB3"}

L1_FLOWS = [
    dict(k="F01", src="EMP", dst="SES", bidir=True, proto="HTTP", enc=False, pub=True, tb="TB1",
         name="F01 Login y registro\nHTTP · urlencoded",
         desc="POST /login y /signup con userName y password (app/routes/session.js:54-57, :191-198). "
              "La respuesta trae Set-Cookie connect.sid y redirige a /dashboard (app/routes/session.js:116-117). "
              "Cruza TB1.",
         verts=[], lab=(345, 213)),
    dict(k="F02", src="ADM", dst="SES", bidir=True, proto="HTTP", enc=False, pub=True, tb="TB1",
         name="F02 Login de admin\nHTTP · urlencoded",
         desc="Mismo POST /login; si el usuario es admin redirige a /benefits (app/routes/session.js:117). "
              "Cruza TB1.",
         verts=[], lab=(285, 138)),
    dict(k="F03", src="EMP", dst="BIZ", bidir=True, proto="HTTP", enc=False, pub=True, tb="TB1",
         name="F03 Perfil, aportes,\nallocations, memos, /learn\nHTTP · formulario + cookie",
         desc="GET/POST a /profile, /contributions, /allocations/:userId, /memos y /learn con la cookie connect.sid "
              "(app/routes/index.js:47-73). El POST /profile lleva firstName, lastName, ssn, dob, address, "
              "bankAcc y bankRouting (app/routes/profile.js:42-50). La respuesta es HTML (vía Swig) o el 302 de /learn "
              "(app/routes/index.js:72). Cruza TB1.",
         verts=[], lab=(300, 362)),
    dict(k="F04", src="ADM", dst="BIZ", bidir=True, proto="HTTP", enc=False, pub=True, tb="TB1",
         name="F04 Beneficios\nHTTP · formulario + cookie",
         desc="GET/POST /benefits (app/routes/index.js:55-56); el POST lleva userId y benefitStartDate "
              "(app/routes/benefits.js:30-33). Solo exige isLoggedIn. Cruza TB1.",
         verts=[], lab=(345, 287)),
    dict(k="F05", src="EMP", dst="RES", bidir=True, proto="HTTP", enc=False, pub=True, tb="TB1",
         name="F05 /research\nHTTP · query url+symbol ↔ HTML",
         desc="GET /research?url=&symbol= (app/routes/research.js:14-15). La respuesta es el cuerpo del sitio "
              "externo escrito tal cual con Content-Type text/html (app/routes/research.js:18-27). Cruza TB1.",
         verts=[], lab=(300, 483)),
    dict(k="F06", src="EMP", dst="KHA", bidir=False, proto="HTTPS solo en el enlace del menú", enc=False, pub=True,
         tb=None,
         name="F06 El navegador sigue el 302 de /learn\nHTTPS solo en el enlace del menú",
         desc="La app solo emite el 302 con Location=req.query.url (app/routes/index.js:70-73, parte de la "
              "respuesta de F03); el servidor no contacta a Khan Academy, lo hace el navegador. El destino lo "
              "controla el cliente (open redirect, AM-03): HTTPS solo vale para el enlace legítimo del menú, "
              "que apunta a Khan Academy (app/views/layout.html:62); con otra URL el navegador va adonde diga "
              "el enlace. No pasa por el contenedor web ni cruza ningún límite: Khan Academy queda fuera de "
              "las cajas del diagrama.",
         verts=[(100, 775), (1050, 775)], lab=(575, 775)),
    dict(k="F07", src="SES", dst="SWG", bidir=True, proto="En proceso", enc=False, pub=False, tb=None,
         name="F07 Contexto ↔ HTML\nen proceso",
         desc="res.render('login' | 'signup' | 'dashboard', contexto) (app/routes/session.js:45-50, :82-89, "
              ":126-135, :239-242, :269-272); Swig devuelve el HTML que la ruta envía al cliente.",
         verts=[], lab=(575, 195)),
    dict(k="F08", src="BIZ", dst="SWG", bidir=True, proto="En proceso", enc=False, pub=False, tb=None,
         name="F08 Contexto ↔ HTML\nen proceso",
         desc="res.render('profile' | 'contributions' | 'allocations' | 'benefits' | 'memos', datos del DAO) "
              "(p. ej. app/routes/profile.js:33-36, app/routes/memos.js:27-31).",
         verts=[], lab=(575, 308)),
    dict(k="F09", src="SES", dst="MEM", bidir=True, proto="En proceso", enc=False, pub=False, tb=None,
         name="F09 req.session\nen memoria",
         desc="Lectura y escritura de req.session.userId (app/routes/session.js:37,116), regenerate "
              "(app/routes/session.js:234) y destroy (app/routes/session.js:122).",
         verts=[], lab=(600, 108)),
    dict(k="F10", src="SES", dst="BIZ", bidir=False, proto="En proceso", enc=False, pub=False, tb=None,
         name="F10 isLoggedIn / isAdmin\nen proceso",
         desc="Middlewares encadenados en las rutas (app/routes/index.js:44-76). isAdmin se define "
              "(app/routes/session.js:25-34) pero ninguna ruta lo usa; el arreglo está comentado en app/routes/index.js:57-60.",
         verts=[], lab=(475, 250)),
    dict(k="F11", src="SES", dst="DB", bidir=True, proto="MongoDB (TCP 27017)", enc=False, pub=False, tb="TB2",
         name="F11 users, counters,\nallocations\nMongoDB · TCP 27017",
         desc="findOne e insert en users (app/data/user-dao.js:17-47, :91-93, :98-100), findAndModify en counters "
              "(app/data/user-dao.js:110-119) y upsert en allocations (app/routes/session.js:20; app/data/allocations-dao.js:29-33). "
              "Sin TLS ni credenciales (MONGODB_URI: docker-compose.yml:8). Cruza TB2.",
         verts=[], lab=(830, 206)),
    dict(k="F12", src="BIZ", dst="DB", bidir=True, proto="MongoDB (TCP 27017)", enc=False, pub=False, tb="TB2",
         name="F12 perfil, aportes,\nallocations, memos, beneficios\nMongoDB · TCP 27017",
         desc="Lecturas y escrituras en users (app/data/profile-dao.js:78-82, :94-110; app/data/benefits-dao.js:16-30), "
              "contributions (app/data/contributions-dao.js:28-34, :57-82), allocations (app/data/allocations-dao.js:86) y memos "
              "(app/data/memos-dao.js:23, :28-30). Sin TLS ni credenciales (docker-compose.yml:8). Cruza TB2.",
         verts=[], lab=(830, 294)),
    dict(k="F13", src="RES", dst="EXT", bidir=True, proto="HTTP/HTTPS", enc=False, pub=True, tb="TB3",
         name="F13 GET url+symbol ↔ cuerpo\nHTTP/HTTPS · needle",
         desc="needle.get(req.query.url + req.query.symbol) (app/routes/research.js:15-16). El destino por defecto "
              "es https://finance.yahoo.com/quote/ (app/views/research.html:17) pero lo decide el cliente; "
              "no hay lista de destinos permitidos. Cruza TB3.",
         verts=[], lab=(760, 598)),
    dict(k="F14", src="RES", dst="SWG", bidir=True, proto="En proceso", enc=False, pub=False, tb=None,
         name="F14 Contexto ↔ HTML\nen proceso",
         desc="Sin symbol en la query, el research proxy renderiza el formulario: res.render('research', "
              "contexto) (app/routes/research.js:31-33); Swig devuelve el HTML que la ruta envía al cliente.",
         verts=[], lab=(615, 455)),
]

# Posición de las etiquetas solo para el render SVG (Threat Dragon ubica las suyas a mitad del flujo)
LABEL_POS = {
    "L0": {f["k"]: f["lab"] for f in L0_FLOWS if f.get("lab")},
    "L1": {f["k"]: f["lab"] for f in L1_FLOWS if f.get("lab")},
}

NODE_PROPS = {
    "SES": dict(isWebApplication=True, privilegeLevel="anónimo → usuario"),
    "BIZ": dict(isWebApplication=True, privilegeLevel="usuario autenticado"),
    "RES": dict(isWebApplication=True, privilegeLevel="usuario autenticado"),
    "SWG": dict(isWebApplication=True, privilegeLevel="servidor"),
    "DB": dict(storesCredentials=True, isEncrypted=False),
    "MEM": dict(storesCredentials=False, isEncrypted=False),
    "NG": dict(isWebApplication=True, privilegeLevel="servidor"),
}
DESCRIPCIONES = {
    "EMP": "Empleado autenticado de RetireEasy. Cuentas semilla en artifacts/db-reset.js:12-37. "
           "Llega por HTTP sin TLS (server.js:144-147).",
    "ADM": "Usuario con isAdmin=true (artifacts/db-reset.js:20). Tras el login va a /benefits "
           "(app/routes/session.js:117).",
    "EXT": "Destino de las peticiones del research proxy. Por defecto https://finance.yahoo.com/quote/ "
           "(app/views/research.html:17); el cliente puede cambiar la URL (app/routes/research.js:15).",
    "KHA": "Destino del enlace Learning Resources (app/views/layout.html:62). La app solo responde 302 "
           "(app/routes/index.js:70-73); quien conecta es el navegador, por eso queda fuera de las cajas de "
           "confianza. El destino real del 302 lo elige el cliente (open redirect).",
    "SES": "express-session (server.js:78-102) y app/routes/session.js: login (:53-119), signup (:189-254), "
           "logout (:121-123) y los middlewares isLoggedIn (:36-42) e isAdmin (:25-34). Usa UserDAO "
           "(app/data/user-dao.js).",
    "BIZ": "Rutas de negocio (app/routes/index.js:47-73): profile, contributions, allocations, benefits, memos "
           "y /learn, con sus DAO en app/data/. Todas exigen isLoggedIn; /benefits no exige isAdmin "
           "(app/routes/index.js:55-56).",
    "RES": "app/routes/research.js:12-34: needle.get(req.query.url + req.query.symbol) y devuelve el cuerpo "
           "sin filtrar.",
    "SWG": "Swig 1.4.2 vía consolidate (server.js:116-118) con autoescape desactivado (server.js:135-142). "
           "Vistas en app/views/.",
    "DB": "MongoDB, imagen mongo:4.4 (docker-compose.yml:14). Base nodegoat con las colecciones users, allocations, "
          "contributions, memos y counters (artifacts/db-reset.js:71-77). Sin credenciales en MONGODB_URI "
          "(docker-compose.yml:8) ni TLS. Guarda las contraseñas en claro (app/data/user-dao.js:25) y los datos "
          "del perfil sin cifrar (app/data/profile-dao.js:53-65).",
    "MEM": "Almacén de sesiones por defecto de express-session: server.js:78-102 no define store y "
           "express-session 1.15.6 usa MemoryStore (express-session@1.15.6/index.js:99). Guarda el userId de cada sesión "
           "(app/routes/session.js:116). Se pierde al reiniciar.",
    "NG": "Toda la aplicación NodeGoat (RetireEasy): contenedor web con Express y contenedor mongo "
          "(docker-compose.yml:3-17).",
}
BOUND_DESC = {
    "B0": "Los dos contenedores de docker compose: web y mongo (docker-compose.yml:3-17).",
    "B_CLI": "Lado Internet de TB1: navegadores de empleados y administradores, no confiables. El puerto 4000 se "
             "publica como 4000:4000 (docker-compose.yml:10-11) y el servidor escucha en HTTP (server.js:144-147).",
    "B_WEB": "Servicio web de docker compose (docker-compose.yml:4-11): imagen node:12-alpine (Dockerfile:7), "
             "usuario node (Dockerfile:17). Aloja los cuatro procesos de Express y la MemoryStore.",
    "B_MDB": "TB2: red Docker del proyecto compose. Mongo solo se expone a esa red (expose 27017, "
             "docker-compose.yml:16-17) y MONGODB_URI no lleva credenciales (docker-compose.yml:8).",
    "B_EXT": "TB3: destinos que contacta el servidor con needle.get (app/routes/research.js:15-16). No hay lista "
             "de destinos permitidos. Khan Academy no está en esta caja: al destino del 302 de /learn lo "
             "contacta el navegador, no el servidor (app/routes/index.js:70-73).",
}

SEV = {"Crítico": "High", "Alto": "High", "Medio": "Medium", "Bajo": "Low"}


def ports(key):
    groups = {}
    for g in ("top", "right", "bottom", "left"):
        groups[g] = {"position": g, "attrs": {"circle": {"r": 4, "magnet": True, "stroke": "#5F95FF",
                     "strokeWidth": 1, "fill": "#fff", "style": {"visibility": "hidden"}}}}
    return {"groups": groups, "items": [{"group": g, "id": uid(key, "port", g)} for g in groups]}


def threats_for(diagram, key):
    """Amenazas de data.AMENAZAS colgadas del elemento `key`. Solo el nivel 1 las lleva."""
    if diagram != "L1":
        return []
    out = []
    for a in AMENAZAS:
        if a["elem"] != key:
            continue
        r = riesgo(a["impacto"], a["prob"])
        mitigacion = f'[{a["respuesta"]}] {a["mitigacion"]}'
        extra = []
        if a.get("asvs"):
            extra.append("ASVS " + ", ".join(a["asvs"]))
        if a.get("control"):
            extra.append("Control: " + a["control"])
        if extra:
            mitigacion += " (" + " · ".join(extra) + ")"
        out.append({
            "id": uid("threat", a["id"]),
            "number": int(a["id"].split("-")[1]),
            "title": f'{a["id"]} {a["titulo"]}',
            "type": a["stride"],
            "modelType": "STRIDE",
            "status": a["estado"],
            "severity": SEV[r],
            "score": f'{r} (Impacto {a["impacto"]} × Probabilidad {a["prob"]})',
            "description": a["escenario"],
            "mitigation": mitigacion,
        })
    return out


def node_cell(diagram, key, tipo, name, x, y, w, h, z):
    thr = threats_for(diagram, key)
    open_ = any(t["status"] == "Open" for t in thr)
    stroke = {"stroke": "red" if open_ else "#333333", "strokeWidth": 2.5 if open_ else 1.5, "strokeDasharray": ""}
    data = {"name": name, "description": DESCRIPCIONES.get(key, ""), "isTrustBoundary": False,
            "outOfScope": False, "reasonOutOfScope": "", "threats": thr, "hasOpenThreats": open_}
    if tipo == "process":
        data.update(type="tm.Process", handlesCardPayment=False, handlesGoodsOrServices=False,
                    isWebApplication=False, privilegeLevel="")
        attrs = {"text": {"text": name}, "body": stroke}
    elif tipo == "store":
        data.update(type="tm.Store", isALog=False, storesCredentials=False, isEncrypted=False, isSigned=False)
        attrs = {"text": {"text": name}, "topLine": stroke, "bottomLine": stroke}
    else:
        data.update(type="tm.Actor", providesAuthentication=False)
        attrs = {"text": {"text": name}, "body": stroke}
    data.update(NODE_PROPS.get(key, {}))
    return {"position": {"x": x, "y": y}, "size": {"width": w, "height": h}, "attrs": attrs,
            "visible": True, "shape": tipo, "zIndex": z, "ports": ports(diagram + key),
            "id": uid(diagram, key), "data": data}


def boundary_cell(diagram, key, name, x, y, w, h):
    return {"position": {"x": x, "y": y}, "size": {"width": w, "height": h},
            "attrs": {"label": {"text": name}}, "visible": True, "shape": "trust-boundary-box",
            "id": uid(diagram, key), "zIndex": -1,
            "data": {"type": "tm.BoundaryBox", "name": name, "description": BOUND_DESC.get(key, ""),
                     "isTrustBoundary": True, "hasOpenThreats": False}}


def flow_cell(diagram, f, z):
    thr = threats_for(diagram, f["k"])
    open_ = any(t["status"] == "Open" for t in thr)
    line = {"stroke": "red" if open_ else "#333333", "targetMarker": {"name": "block"},
            "sourceMarker": {"name": "block" if f["bidir"] else ""}, "strokeDasharray": ""}
    return {"shape": "flow", "attrs": {"line": line}, "width": 200, "height": 100, "zIndex": z,
            "labels": [{"markup": [{"tagName": "ellipse", "selector": "labelBody"},
                                   {"tagName": "text", "selector": "labelText"}],
                        "attrs": {"labelText": {"text": f["name"], "textAnchor": "middle",
                                                "textVerticalAnchor": "middle"},
                                  "labelBody": {"ref": "labelText", "refRx": "50%", "refRy": "60%", "fill": "#fff",
                                                "strokeWidth": 0}},
                        "position": {"distance": 0.5, "args": {"keepGradient": True, "ensureLegibility": True}}}],
            "connector": "smooth",
            "data": {"type": "tm.Flow", "name": f["name"], "description": f["desc"], "outOfScope": False,
                     "reasonOutOfScope": "", "hasOpenThreats": open_, "isBidirectional": f["bidir"],
                     "isEncrypted": f["enc"], "isPublicNetwork": f["pub"], "protocol": f["proto"],
                     "threats": thr, "isTrustBoundary": False},
            "id": uid(diagram, f["k"]), "source": {"cell": uid(diagram, f["src"])},
            "target": {"cell": uid(diagram, f["dst"])},
            "vertices": [{"x": vx, "y": vy} for vx, vy in f["verts"]]}


def diagram(diag_id, key, title, desc, nodes, bounds, flows):
    cells = [boundary_cell(key, *b) for b in bounds]
    z = 3
    for n in nodes:
        cells.append(node_cell(key, *n, z))
        z += 1
    for f in flows:
        cells.append(flow_cell(key, f, z))
        z += 1
    return {"version": "2.6.2", "title": title, "description": desc, "diagramType": "STRIDE",
            "placeholder": "", "thumbnail": "./public/content/images/thumbnail.stride.jpg",
            "id": diag_id, "cells": cells}


def build_model():
    max_n = max((int(a["id"].split("-")[1]) for a in AMENAZAS), default=0)
    if AMENAZAS:
        amenazas = f"{len(AMENAZAS)} amenazas STRIDE en los elementos y flujos del nivel 1."
    else:
        amenazas = "Las amenazas STRIDE se añaden en la fase de modelado de amenazas."
    return {
        "version": "2.6.2",
        "summary": {"title": TITULO, "owner": " / ".join(EQUIPO),
                    "description": "Modelo de amenazas de NodeGoat (RetireEasy, OWASP) sobre el fork Esaban17/NodeGoat, "
                                   "commit base c5cb68a. DFD de nivel 0 y nivel 1 con tres límites de confianza "
                                   "(TB1 Internet ↔ contenedor web, TB2 contenedor web ↔ contenedor mongo, "
                                   "TB3 contenedor web ↔ Internet saliente). " + amenazas +
                                   " Diseño en security/diseño/diseño.md.",
                    "id": 0},
        "detail": {
            "contributors": [{"name": n} for n in EQUIPO],
            "diagrams": [
                diagram(0, "L0", "Nivel 0 – Contexto",
                        "NodeGoat como un solo proceso y sus actores externos.",
                        L0_NODES, L0_BOUNDS, L0_FLOWS),
                diagram(1, "L1", "Nivel 1 – Componentes",
                        "Procesos de Express, almacenes y flujos con protocolo y dato, en cuatro zonas de confianza. "
                        "Los límites TB1, TB2 y TB3 son los cruces entre la zona del contenedor web y las otras tres. "
                        "Khan Academy queda fuera de las cajas: solo la contacta el navegador.",
                        L1_NODES, L1_BOUNDS, L1_FLOWS),
            ],
            "diagramTop": 2,
            "reviewer": "",
            "threatTop": max_n,
        },
    }


def validate(m):
    """Comprobaciones del diseño: si algo no cuadra, el script falla en vez de escribir un modelo roto."""
    ds = m["detail"]["diagrams"]
    assert len(ds) == 2, "el modelo debe tener 2 diagramas"
    ids = [c["id"] for d in ds for c in d["cells"]]
    assert len(ids) == len(set(ids)), "hay ids de celda repetidos"
    for d in ds:
        by_id = {c["id"]: c for c in d["cells"]}
        for c in d["cells"]:
            if c["shape"] != "flow":
                continue
            assert c["source"]["cell"] in by_id and c["target"]["cell"] in by_id, f'flujo sin extremos: {c["data"]["name"]}'
            assert c["data"]["protocol"].strip() and c["data"]["name"].strip(), "flujo sin protocolo o sin nombre"
    boxes = [c["data"]["name"] for c in ds[1]["cells"] if c["shape"] == "trust-boundary-box"]
    assert len(boxes) >= 3, "el nivel 1 necesita al menos 3 límites de confianza"
    for tb, nombre in TB_NOMBRES.items():
        assert any(b.startswith(tb) and nombre in b for b in boxes), f"falta el límite {tb}: {nombre}"
    # El TB que declara cada flujo tiene que coincidir con las zonas que dibuja.
    for f in L1_FLOWS:
        esperado = TB_DE_PAR.get(frozenset((ZONA[f["src"]], ZONA[f["dst"]])))
        assert f["tb"] == esperado, f'{f["k"]}: declara {f["tb"]} pero las zonas dan {esperado}'
        if esperado:
            assert esperado in f["desc"], f'{f["k"]}: la descripción no menciona {esperado}'
    claves = {n[0] for n in L1_NODES} | {f["k"] for f in L1_FLOWS}
    for a in AMENAZAS:
        assert a["elem"] in claves, f'{a["id"]}: elem {a["elem"]!r} no existe en el nivel 1'
        assert a["mitigacion"].strip(), f'{a["id"]}: mitigación vacía'


if __name__ == "__main__":
    out = sys.argv[1]
    model = build_model()
    validate(model)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(model, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    n = sum(len(c["data"].get("threats", [])) for d in model["detail"]["diagrams"] for c in d["cells"])
    print("amenazas en el modelo:", n)
