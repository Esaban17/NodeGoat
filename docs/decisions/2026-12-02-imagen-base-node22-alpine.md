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

## Actualización tras la revisión

- **La línea base de Trivy pasa de 5 entradas a 3.** Se quitan las 5 de `node:12-alpine` (zlib y libcrypto1.1/libssl1.1). Entran 3 que trae la base más reciente disponible, `node:22-alpine` (Alpine 3.24.4):
  - CVE-2026-107494 y CVE-2026-124709: libcrypto3/libssl3 3.5.9-r0, DoS en la pila QUIC de OpenSSL.
  - CVE-2026-140044: busybox, busybox-binsh y ssl_client 1.37.0-r31, divulgación de información por el httpd de busybox.
- Esas 3 vienen de la base, no de una regresión del código: el 2026-12-02 el tag `node:22-alpine` sigue apuntando al digest fijado, es decir, no hay una imagen más nueva de `node:22-alpine` que ya traiga las correcciones. Cada entrada se comprobó necesaria: con `.trivyignore.yaml` vacío el gate sale con 1 y muestra exactamente esos 3 IDs; con las 3 entradas sale con 0.
- Esto matiza la regla "ningún PR de corrección añade entradas a la línea base" del ADR [gates-trinquete-con-linea-base](./2026-12-02-gates-trinquete-con-linea-base.md). La regla sigue valiendo para la deuda del propio repo. Las vulnerabilidades del SO que trae una base nueva, sin corrección publicada, entran con justificación y destino (actualizar el digest con Dependabot) y la línea base sigue decreciendo en total (5 → 3).
- **Alternativa evaluada y pospuesta:** `RUN apk del --no-network apk-tools libapk ssl_client libssl3 libcrypto3` en la etapa de runtime.
  - Dejaría 1 excepción en vez de 3 (CVE-2026-140044, que afecta a busybox y busybox-binsh) y quitaría el gestor `apk` de la imagen.
  - Se pospone porque no se probó con el flujo completo (healthcheck, `db-reset`) y los nombres de paquete fijos pueden romper el build al actualizar el digest.
  - Queda como siguiente paso.
