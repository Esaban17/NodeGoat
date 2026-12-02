# syntax=docker/dockerfile:1
# Endurecido (G4, ADR 2026-12-02-imagen-base-node22-alpine): base LTS fijada por digest del índice
# multi-arquitectura (Dependabot la actualiza), sin npm/yarn en runtime, código de root y usuario no root.

# Etapa 1: dependencias de runtime exactas del lockfile, sin scripts de instalación.
FROM node:22-alpine@sha256:1314fb30ec37592d5845e5a160d522c0e680972aa534549940b8d73bde88481a AS deps
WORKDIR /usr/src/app
COPY package.json package-lock.json ./
# CA corporativa opcional (proxy con inspección TLS) como secreto de BuildKit: nunca queda en la imagen.
RUN --mount=type=secret,id=extra_ca,required=false \
    if [ -s /run/secrets/extra_ca ]; then export NODE_EXTRA_CA_CERTS=/run/secrets/extra_ca; fi; \
    npm ci --omit=dev --ignore-scripts --no-audit --no-fund

# Etapa 2: runtime.
FROM node:22-alpine@sha256:1314fb30ec37592d5845e5a160d522c0e680972aa534549940b8d73bde88481a
# La app no necesita gestores de paquetes para ejecutarse: fuera npm, npx, corepack y yarn.
RUN rm -rf /usr/local/lib/node_modules /opt/yarn-* \
      /usr/local/bin/npm /usr/local/bin/npx /usr/local/bin/corepack /usr/local/bin/yarn /usr/local/bin/yarnpkg
WORKDIR /home/node/app
# Código y node_modules quedan de root (sin --chown): el usuario node solo puede leerlos.
COPY --from=deps /usr/src/app/node_modules ./node_modules
COPY . .
USER node
EXPOSE 4000
HEALTHCHECK --interval=10s --timeout=5s --start-period=20s --retries=5 \
  CMD ["node", "-e", "require('http').get('http://localhost:4000/login', r => process.exit(r.statusCode === 200 ? 0 : 1)).on('error', () => process.exit(1))"]
CMD ["node", "server.js"]
# EVIDENCIA (este PR no se mergea): el proceso vuelve a correr como root.
USER root
