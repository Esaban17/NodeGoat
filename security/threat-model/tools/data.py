# -*- coding: utf-8 -*-
"""Datos del modelo de amenazas de NodeGoat (RetireEasy).

Reparto del trabajo:
  * dfd.py define los diagramas: nodos, flujos y límites de confianza (grupo G2).
  * Este archivo guarda lo demás. El grupo G3 solo añade amenazas a AMENAZAS y
    regenera con tools/generar.sh: dfd.py las cuelga de cada nodo o flujo por su
    clave `elem`, así que no hace falta editar dfd.py ni render.py.

Claves válidas para `elem` (nivel 1 del DFD; dfd.py rechaza cualquier otra):
  Actores   EMP Empleado · ADM Administrador · EXT Sitio externo (research/needle) · KHA Khan Academy
  Procesos  SES Sesión y autenticación · BIZ Módulos de negocio · RES Research proxy · SWG Motor Swig
  Almacenes DB MongoDB · MEM MemoryStore de sesiones
  Flujos    F01 … F13 (tabla de flujos en security/diseño/diseño.md)
"""

TITULO = "NodeGoat – Modelo de amenazas"
EQUIPO = ["Estuardo Saban", "Luis André Morales"]

# ---------------------------------------------------------------- Matriz 3×3
NIVEL = {"Bajo": 1, "Medio": 2, "Alto": 3, "Baja": 1, "Media": 2, "Alta": 3}


def riesgo(impacto, prob):
    """Prioridad = impacto × probabilidad (matriz 3×3)."""
    s = NIVEL[impacto] * NIVEL[prob]
    if s == 9:
        return "Crítico"
    if s == 6:
        return "Alto"
    if s >= 3:
        return "Medio"
    return "Bajo"


# ---------------------------------------------------------------- Amenazas (G3)
# Cada amenaza es un dict con estas claves:
#   id          "AM-01", "AM-02", … (el número va al campo `number` de Threat Dragon)
#   elem        clave de un nodo o flujo del nivel 1 (ver la lista de arriba)
#   stride      Spoofing | Tampering | Repudiation | Information disclosure |
#               Denial of service | Elevation of privilege
#   titulo      título corto
#   escenario   cómo ocurre (va a `description`)
#   impacto     Alto | Medio | Bajo
#   prob        Alta | Media | Baja
#   respuesta   Mitigar | Aceptar | Transferir | Eliminar
#   mitigacion  qué se hace (va a `mitigation`, no puede estar vacío)
#   estado      Open | Mitigated | NotApplicable
#   asvs        (opcional) lista de ID de la tabla ASVS de diseño.md, p. ej. ["V5.2.4"]
#   control     (opcional) SAST | SCA | IaC | DAST | revisión manual | pentest
# `asvs` y `control` se añaden al final de `mitigation`.
AMENAZAS = []
