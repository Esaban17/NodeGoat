# Imagen base de la app: node:22-alpine fijada por digest, sin npm ni yarn en runtime

- **Estado**: Aceptada
- **Fecha**: 2026-12-02
- **Feature / PR**: ssdlc-nodegoat · (PR G4)
- **Decidió**: flujo (spec aprobado)

## Contexto
- El Dockerfile original usa `node:12-alpine`. Node 12 está fuera de soporte desde 2022 y su Alpine está congelado.
- El runtime de esa imagen incluye npm y yarn, con dependencias vulnerables.
- La app depende de `mongodb@2.2.36` y `bson@1.0.x`, que son viejas, y corre contra `mongo:4.4`.
- El enunciado pide una "imagen base mínima, usuario no root, versiones fijas". El usuario exige que el cambio no rompa la app: debe arrancar y el login debe funcionar.
- Hoy (2026-12-02) Node 20 ya está fuera de soporte. Node 22 está en LTS de mantenimiento hasta abril de 2027 y Node 24 es el LTS activo.

## Decisión
- Las dos etapas usan `node:22-alpine@sha256:<digest>`. El digest se obtiene al implementar.
- En la etapa de dependencias se ejecuta `npm ci --omit=dev --ignore-scripts`.
- En runtime se borran npm, npx, corepack y yarn. El código y `node_modules` pertenecen a root y son de solo lectura para el usuario `node`.
- Se usa `USER node`, `HEALTHCHECK` con `node -e` y `CMD ["node","server.js"]`.
- La CA corporativa entra como secreto opcional de BuildKit (`--mount=type=secret,id=extra_ca,required=false`), que nunca queda en la imagen.

**Respaldo**: si con Node 22 la app no arranca o el login falla, y no hay una corrección de una o dos líneas, se usa `node:12-alpine` fijado por digest con el mismo endurecimiento. En ese caso se registra la excepción "runtime EOL" en la política, con su justificación (driver `mongodb@2`), y se actualiza este ADR.

## Por qué
- Node 22 es la LTS soportada más conservadora para hoy. Saltar a Node 24 añade riesgo con un driver de Mongo de 2018 sin aportar nada a la rúbrica.
- Quitar npm y yarn del runtime elimina gran parte de los hallazgos de la imagen y reduce la superficie de ataque. La app no los necesita para ejecutarse.
- Un digest fijo da builds reproducibles. Dependabot (ecosistema docker) lo actualiza.

## Alternativas descartadas
- Mantener `node:12-alpine`: es un runtime EOL; solo queda como respaldo documentado.
- `node:24-alpine`: más riesgo de incompatibilidad, sin beneficio para el proyecto.
- distroless (`gcr.io/distroless/nodejs22`): no tiene shell, y el compose usa `sh -c` con `nc` para esperar a Mongo y ejecutar el seed. Cambiar el arranque es más trabajo y más riesgo hoy.
- `apk upgrade` en el build: hace el build no reproducible y, detrás de Zscaler, necesita la CA también para apk. Se prefiere actualizar el digest.

## Consecuencias
- El comando del compose cambia de `npm start` a `node server.js`, porque npm ya no existe en la imagen.
- Hay que verificar el login con docker compose en local y en el job DAST (prueba de humo).
- Si se usa el respaldo, la política debe declarar la excepción y el plan (migrar `mongodb` a 3.x o superior).
