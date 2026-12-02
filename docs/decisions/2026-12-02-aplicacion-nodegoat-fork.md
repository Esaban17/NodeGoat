# Aplicación del proyecto final: OWASP NodeGoat sobre el fork Esaban17/NodeGoat

- **Estado**: Aceptada
- **Fecha**: 2026-12-02
- **Feature / PR**: ssdlc-nodegoat · (PR del grupo G1 cuando exista)
- **Decidió**: usuario

## Contexto
El proyecto final del curso de Ciberseguridad (Universidad Galileo) pide tomar una aplicación pública de código abierto y llevarla por todo el SSDLC en un fork público de GitHub con GitHub Actions. El equipo son Estuardo Saban (26004193) y Luis André Morales (20077954). La entrega es el 2026-12-02 y se califica el último commit en `main` antes de la hora límite.

## Decisión
Se usa OWASP NodeGoat (Node.js + Express + MongoDB) sobre el fork existente `Esaban17/NodeGoat`, con rama por defecto `main`. `upstream` (OWASP/NodeGoat) es solo de lectura: ningún PR va hacia upstream.

## Por qué
- El fork ya existe y está clonado; no hay que montar nada nuevo el día de la entrega.
- NodeGoat es vulnerable a propósito y sus vulnerabilidades están documentadas en el código (comentarios "Fix for A…"). Eso permite elegir correcciones pequeñas, seguras y fáciles de defender.
- El stack (Node + Mongo + Docker) se levanta con docker-compose en el runner, que es lo que exige la etapa DAST.

## Alternativas descartadas
- Juice Shop o WebGoat: más grandes; su pipeline y su build tardan más, y no hay fork preparado.
- Spring PetClinic: no es vulnerable a propósito, así que hay menos hallazgos reales que corregir y que mostrar.

## Consecuencias
- En un fork, `gh pr create` apunta por defecto al repositorio padre. Todo PR debe crearse con `--repo Esaban17/NodeGoat --base main`.
- La app es vulnerable a propósito, así que los gates necesitan una línea base explícita (ver `2026-12-02-gates-trinquete-con-linea-base.md`).
- Las dependencias y la imagen base (`node:12-alpine`) son muy viejas, y actualizarlas puede romper la app. Cada cambio de ese tipo exige verificar el login.
