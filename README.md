# Proyecto final de Ciberseguridad: SSDLC sobre OWASP NodeGoat

**Universidad Galileo · Ciberseguridad.** Integrantes:

- Estuardo Saban (26004193)
- Luis André Morales (20077954)

Este fork lleva OWASP NodeGoat, una app Node.js + Express + MongoDB vulnerable a propósito, por el ciclo de desarrollo seguro:

1. diagnóstico de madurez;
2. diseño;
3. modelo de amenazas;
4. pipeline DevSecOps con gates reales;
5. remediación de 5 hallazgos con PR de antes y después;
6. plan de pentest y madurez final.

Todo se ejecuta solo en contenedores propios (local o el runner de GitHub Actions) y los escaneos apuntan únicamente a esa instancia.

## Mapa del repositorio

| Ruta | Qué contiene |
|---|---|
| [`.github/workflows/devsecops.yml`](.github/workflows/devsecops.yml) | Pipeline de 7 etapas en cada PR hacia `main` |
| [`.semgrep/`](.semgrep/) | 4 reglas SAST propias y sus pruebas (`semgrep --test`) |
| [`.zap/rules.tsv`](.zap/rules.tsv), [`.zap/plan.yaml`](.zap/plan.yaml) | Reglas del baseline (FAIL / WARN / IGNORE) y plan autenticado de ZAP |
| [`infra/`](infra/) | `Dockerfile` endurecido y `docker-compose.yml` |
| [`security/madurez.md`](security/madurez.md) | OWASP SAMM: actual, objetivo y después |
| [`security/diseño/`](security/diseño/) | Arquitectura, DFD con límites de confianza, clasificación de datos y requisitos ASVS |
| [`security/threat-model/`](security/threat-model/) | Modelo de Threat Dragon (`nodegoat.json`) y la tabla STRIDE con la matriz de trazabilidad (`amenazas.md`) |
| [`security/pipeline.md`](security/pipeline.md) | Herramientas, versiones, por qué se eligieron y reproducción en local |
| [`security/politica-de-bloqueo.md`](security/politica-de-bloqueo.md) | Qué bloquea y qué solo avisa cada gate; líneas base y excepciones |
| [`security/sbom/`](security/sbom/), [`security/vex/`](security/vex/) | SBOM CycloneDX y la declaración OpenVEX (swig) |
| [`security/resultados.md`](security/resultados.md) | Conteos por herramienta, los 5 hallazgos principales de SAST y de DAST, y la priorización SCA |
| [`security/remediacion.md`](security/remediacion.md) | H1 a H5 corregidos (un PR cada uno) y las excepciones vigentes |
| [`security/pentest-plan.md`](security/pentest-plan.md) | Plan de pentest basado en el modelo de amenazas (OWASP WSTG) |
| [`security/reportes/`](security/reportes/) | Reportes reales: `antes/` (código original) y `despues/` (PR de corrección y escaneo activo local) |
| [`security/scripts/`](security/scripts/) | `escanear-local.sh` (etapas en local), `test-guard-zap.sh` (prueba de que ZAP solo acepta la app local), `publicar.sh` (Dependency-Track y DefectDojo) y `generar-pdf.sh` (documento técnico) |
| [`docs/decisions/`](docs/decisions/) | Decisiones (ADR) con sus alternativas |

El documento técnico en PDF se genera en `security/informe/` y las capturas van en `security/capturas/`.

## Levantar la app (desde `infra/`)

Hace falta Docker con Compose v2. El puerto se publica solo en `127.0.0.1`.

```bash
HOST_PORT=4100 docker compose -p nodegoat-local -f infra/docker-compose.yml up -d --build --wait
# Abrir http://localhost:4100 · usuario de prueba: user1 / User1_123 (cuenta semilla pública de la app)
docker compose -p nodegoat-local -f infra/docker-compose.yml down -v
```

- El contenedor `web` siembra la base y arranca con `node server.js`.
- Corre sin privilegios y con la raíz de solo lectura.
- `mongo` va fijado por digest.

## Pipeline en CI

[`devsecops.yml`](.github/workflows/devsecops.yml) corre en cada pull request hacia `main`, en este orden: `secretos`, `sast` y `sca` → `build` → `iac` y `dast` → `publicacion`.

- **Permisos y fijación.** El token es de solo lectura (`contents: read`). Las herramientas son imágenes fijadas por digest y las acciones, por SHA.
- **Reportes.** Quedan como artefactos del run (`reportes-secretos`, `reportes-sast`, `reportes-sca`, `reportes-iac`, `reportes-dast`, por 30 días).
- **Cómo lanzarlo.** Abre un PR contra `main` con `gh pr create --repo Esaban17/NodeGoat --base main`.
- **Evidencia de bloqueo.** El PR #7 introduce un secreto, un `eval` y una dependencia vulnerable a propósito, y queda en rojo ([run `46957303897`](https://github.com/Esaban17/NodeGoat/actions/runs/46957303897)).

## Cada etapa en local

[`security/scripts/escanear-local.sh`](security/scripts/escanear-local.sh) ejecuta los mismos comandos del workflow con las mismas imágenes: las lee del bloque `env:` del workflow, así que no hay digests duplicados. Deja los reportes en `reportes/`, que está en `.gitignore`, y termina con código 1 si falla algún gate.

```bash
bash security/scripts/escanear-local.sh secretos     # Gitleaks
bash security/scripts/escanear-local.sh sast         # Semgrep + pruebas de reglas + gate contra main + propiedades (Node 18+)
bash security/scripts/escanear-local.sh sca          # Syft + Grype (con VEX) + Grant
bash security/scripts/escanear-local.sh iac          # build + Trivy + Checkov
bash security/scripts/escanear-local.sh dast         # app + humo de login + ZAP baseline + ZAP autenticado
bash security/scripts/escanear-local.sh dast-full    # escaneo ACTIVO autenticado (solo local): reportes/zap-full.{html,json}
bash security/scripts/escanear-local.sh todo         # secretos, sast, sca, iac y dast
```

Para DAST, el script levanta su propia instancia: proyecto `COMPOSE_PROJECT_NAME`, `nodegoat-local` por defecto, en `HOST_PORT=4100`, y la baja con `down -v` al terminar.

- **Dónde apunta ZAP.** ZAP comparte la red del contenedor `web`, así que `http://localhost:4000` es la propia app. El script **rechaza** cualquier `ZAP_TARGET` que no sea `http://localhost` o `http://127.0.0.1`.
- **Qué excluye `dast-full`.** `/logout`, `/signup` (no crea cuentas) y `/research`, que hace peticiones salientes con la URL del request. El escaneo activo no corre en CI porque puede tumbar la app.
- **Comandos uno por uno.** Están en [`security/pipeline.md`](security/pipeline.md#reproducir-en-local-docker).
- **Verificación E2E.** La del árbol integrado (Playwright, 17 pruebas sobre los flujos de [`docs/feature-map.md`](docs/feature-map.md)) pasó en local.

## Detrás de un proxy corporativo (Zscaler u otro con inspección TLS)

**Nunca se desactiva la verificación TLS.** En su lugar, se confía en la CA corporativa:

```bash
export EXTRA_CA_BUNDLE=/ruta/a/ca-bundle.pem
docker build --secret id=extra_ca,src="$EXTRA_CA_BUNDLE" -f infra/Dockerfile .   # o: docker compose -f infra/docker-compose.yml build
```

- **En el build.** La CA entra como secreto de BuildKit, solo durante `npm ci`, y **no** queda en la imagen.
- **Con `escanear-local.sh`.** Si `EXTRA_CA_BUNDLE` apunta a un archivo (ruta absoluta; si no existe, el script termina con error), el script lo monta en cada contenedor de escaneo (ZAP no lo necesita: solo habla con la app local) en `/etc/ssl/extra-ca.pem` y exporta `SSL_CERT_FILE`, `REQUESTS_CA_BUNDLE` y `NODE_EXTRA_CA_CERTS`.
- **Con `publicar.sh`.** Lo pasa a `curl --cacert`.
- **En GitHub Actions.** No hace falta.

## Variables de entorno

| Variable | Dónde | Si falta |
|---|---|---|
| `COOKIE_SECRET` | App: secreto de la cookie de sesión (`config/env/all.js`) | Valor aleatorio por proceso: las sesiones se invalidan al reiniciar. El compose no la pasa al contenedor |
| `CRYPTO_KEY` | App: solo la usa código comentado de `profile-dao.js` | Valor aleatorio por proceso |
| `ZAP_API_KEY` | Solo `test/security/profile-test.js` (prueba heredada de NodeGoat) | Vacía |
| `PORT`, `MONGODB_URI` | App | `4000` y `mongodb://localhost:27017/nodegoat` (el compose fija `mongodb://mongo:27017/nodegoat`) |
| `HOST_PORT` | Compose: puerto publicado en `127.0.0.1` | `4000` (`escanear-local.sh` usa `4100`) |
| `NODEGOAT_IMAGE` | Compose: imagen de `web` (el CI usa `nodegoat:ci` con `--no-build`) | `nodegoat:local` |
| `EXTRA_CA_BUNDLE` | Build, `escanear-local.sh` y `publicar.sh` | Sin CA extra |
| `DT_URL`, `DT_API_KEY`, `DD_URL`, `DD_TOKEN` | `publicar.sh` y el job `publicacion` (secretos del repo) | La publicación se omite y el resumen del job lo dice |

Ningún secreto real está en el repo: los valores fijos que traía NodeGoat se quitaron en el PR #4.

## Publicación en Dependency-Track y DefectDojo

Las instancias son locales, así que la publicación se hace desde una terminal del equipo con los artefactos de un run en verde. `publicar.sh` espera los reportes en una sola carpeta; `gh run download` crea una subcarpeta por artefacto, y por eso se aplanan:

```bash
RUN=$(gh run list --repo Esaban17/NodeGoat --workflow devsecops --event pull_request --status success --limit 1 --json databaseId -q '.[0].databaseId')
D=$(mktemp -d)
gh run download "$RUN" --repo Esaban17/NodeGoat -D "$D" -p 'reportes-*'
mkdir -p "$D/todo" && cp "$D"/reportes-*/* "$D/todo/"
DT_URL=<url-api-dt> DT_API_KEY=… bash security/scripts/publicar.sh dt "$D/todo"   # SBOM → proyecto nodegoat
DD_URL=http://localhost:8090 DD_TOKEN=… bash security/scripts/publicar.sh dd "$D/todo"     # 6 reportes → producto NodeGoat
```

- **Claves.** Se escriben solo en la terminal; nunca se guardan en archivos del repo.
- **URL de Dependency-Track.** `<url-api-dt>` es la URL de su API; se comprueba con `curl -s <url-api-dt>/api/version`.
- **Si existen los secretos del repo.** Con `DT_URL`, `DT_API_KEY`, `DD_URL` y `DD_TOKEN` definidos, el job `publicacion` hace lo mismo en cada PR. Hoy no existen.

## Pendientes manuales del equipo

No se automatizan desde el repositorio (requieren la cuenta de GitHub o las instancias locales del equipo); los comandos exactos están en la especificación (`docs/specs/ssdlc-nodegoat/spec.md`, sección «Pendientes manuales»). Los seis se completaron el 2026-12-02; las capturas están en `security/capturas/`.

1. **Dependency-Track.** Publicar el SBOM, crear la política «Severidad crítica» y guardar las capturas `security/capturas/dt-proyecto.png` y `security/capturas/dt-politica.png`.
2. **DefectDojo.** Importar los reportes y guardar la captura `security/capturas/defectdojo.png`.
3. **Ajustes de GitHub.** Activar Dependabot, secret scanning y push protection. Activar la protección de `main` con checks requeridos y 1 aprobación, y guardar la captura `security/capturas/proteccion-rama.png`.
4. **Bloqueo visible.** Guardar `security/capturas/gate-bloqueado.png`, con el PR #7 mostrando "Merging is blocked".
5. **Otras capturas.** Semgrep en VS Code (`security/capturas/vscode-semgrep.png`) y Threat Dragon (`security/capturas/threat-dragon.png`).
6. **PDF final.** Generar el PDF con `security/scripts/generar-pdf.sh` una vez estén las capturas.

## Uso de IA

Usamos asistentes de IA (Claude) para redactar especificaciones, configurar el pipeline y escribir parte de la documentación y del código de este fork. Todo lo generado fue revisado, ejecutado y verificado por el equipo, que es responsable de lo entregado y puede explicarlo. Los conteos y hallazgos citados salen de ejecuciones reales de las herramientas, nunca de la IA.

---

# NodeGoat

Being lightweight, fast, and scalable, Node.js is becoming a widely adopted platform for developing web applications. This project provides an environment to learn how OWASP Top 10 security risks apply to web applications developed using Node.js and how to effectively address them.

## Getting Started

OWASP Top 10 for Node.js web applications:

### Know it!

This application bundled a tutorial page that explains the OWASP Top 10 vulnerabilities and how to fix them.

Once the application is running, you can access the tutorial page at [http://localhost:4000/tutorial](http://localhost:4000/tutorial) (or the port you have configured).

### Do it!

[A Vulnerable Node.js App for Ninjas](http://nodegoat.herokuapp.com/) to exploit, toast, and fix. You may like to [set up your own copy](#how-to-set-up-your-copy-of-nodegoat) of the app to fix and test vulnerabilities. Hint: Look for comments in the source code.

##### Default user accounts

The database comes pre-populated with these user accounts created as part of the seed data -
* Admin Account - u:`admin` p:`Admin_123`
* User Accounts (u:`user1` p:`User1_123`), (u:`user2` p:`User2_123`)
* New users can also be added using the sign-up page.

## How to Set Up Your Copy of NodeGoat

### OPTION 1 - Run NodeGoat on your machine

1) Install [Node.js](http://nodejs.org/) - NodeGoat requires Node v8 or above

2) Clone the github repository:
   ```
   git clone https://github.com/OWASP/NodeGoat.git
   ```

3) Go to the directory:
   ```
   cd NodeGoat
   ```

4) Install node packages:
   ```
   npm install
   ```

5) Set up MongoDB. You can either install MongoDB locally or create a remote instance:

   * Using local MongoDB:
     1) Install [MongoDB Community Server](https://docs.mongodb.com/manual/administration/install-community/)
     2) Start [mongod](http://docs.mongodb.org/manual/reference/program/mongod/#bin.mongod)

   * Using remote MongoDB instance:
     1) [Deploy a MongoDB Atlas free tier cluster](https://docs.atlas.mongodb.com/tutorial/deploy-free-tier-cluster/) (M0 Sandbox)
     2) [Enable network access](https://docs.atlas.mongodb.com/security/add-ip-address-to-list/) to the cluster from your current IP address
     3) [Add a database user](https://docs.atlas.mongodb.com/tutorial/create-mongodb-user-for-cluster/) to the cluster
     4) Set the `MONGODB_URI` environment variable to the connection string of your cluster, which can be viewed in the cluster's
        [connect dialog](https://docs.atlas.mongodb.com/tutorial/connect-to-your-cluster/#connect-to-your-atlas-cluster). Select "Connect your application",
        set the driver to "Node.js" and the version to "2.2.12 or later". This will give a connection string in the form:
        ```
        mongodb://<username>:<password>@<cluster>/<dbname>?ssl=true&replicaSet=<rsname>&authSource=admin&retryWrites=true&w=majority
        ```
        The `<username>` and `<password>` fields need filling in with the details of the database user added earlier. The `<dbname>` field sets the name of the
        database nodegoat will use in the cluster (eg "nodegoat"). The other fields will already be filled in with the correct details for your cluster.

6) Populate MongoDB with the seed data required for the app:
   ```
   npm run db:seed
   ```
   By default this will use the "development" configuration, but the desired config can be passed as an argument if required.

7) Start the server. You can run the server using node or nodemon:
   * Start the server with node. This starts the NodeGoat application at [http://localhost:4000/](http://localhost:4000/):
     ```
     npm start
     ```
   * Start the server with nodemon, which will automatically restart the application when you make any changes. This starts the NodeGoat application at [http://localhost:5000/](http://localhost:5000/):
     ```
     npm run dev
     ```

#### Customizing the Default Application Configuration

By default the application will be hosted on port 4000 and will connect to a MongoDB instance at localhost:27017. To change this set the environment variables `PORT` and `MONGODB_URI`.

Other settings can be changed by updating the [config file](https://github.com/OWASP/NodeGoat/blob/master/config/env/all.js).

### OPTION 2 - Run NodeGoat on Docker

The repo includes `infra/Dockerfile` and `infra/docker-compose.yml` necessary to set up the app and db instance, then connect them together.

1) Install [docker](https://docs.docker.com/installation/) and [docker compose](https://docs.docker.com/compose/install/) 

2) Clone the github repository:
   ```
   git clone https://github.com/OWASP/NodeGoat.git
   ```

3) Go to the directory:
   ```
   cd NodeGoat
   ```

4) Build the images:
   ```
   docker compose -f infra/docker-compose.yml build
   ```

5) Run the app, this starts the NodeGoat application at http://localhost:4000/:
   ```
   docker compose -f infra/docker-compose.yml up
   ```

### OPTION 3 - Deploy to Heroku

This option uses a free ($0/month) Heroku node server.

Though not essential, it is recommended that you fork this repository and deploy the forked repo.
This will allow you to fix vulnerabilities in your own forked version, then deploy and test it on Heroku.

1) Set up a publicly accessible MongoDB instance:
   1) [Deploy a MongoDB Atlas free tier cluster](https://docs.atlas.mongodb.com/tutorial/deploy-free-tier-cluster/) (M0 Sandbox)
   2) [Enable network access](https://docs.atlas.mongodb.com/security/ip-access-list/#add-ip-access-list-entries) to the cluster from anywhere (CIDR range 0.0.0.0/0)
   3) [Add a database user](https://docs.atlas.mongodb.com/tutorial/create-mongodb-user-for-cluster/) to the cluster

2) Deploy NodeGoat to Heroku by clicking the button below:

   [![Deploy](https://www.herokucdn.com/deploy/button.png)](https://heroku.com/deploy)

   In the Create New App dialog, set the `MONGODB_URI` config var to the connection string of your MongoDB Atlas cluster.
   This can be viewed in the cluster's [connect dialog](https://docs.atlas.mongodb.com/tutorial/connect-to-your-cluster/#connect-to-your-atlas-cluster).
   Select "Connect your application", set the driver to "Node.js" and the version to "2.2.12 or later".
   This will give a connection string in the form:
   ```
   mongodb://<username>:<password>@<cluster>/<dbname>?ssl=true&replicaSet=<rsname>&authSource=admin&retryWrites=true&w=majority
   ```
   The `<username>` and `<password>` fields need filling in with the details of the database user added earlier. The `<dbname>` field sets the name of the
   database nodegoat will use in the cluster (eg "nodegoat"). The other fields will already be filled in with the correct details for your cluster.

## Report bugs, Feedback, Comments

*  Open a new [issue](https://github.com/OWASP/NodeGoat/issues) or contact team by joining chat at [Slack](https://owasp.slack.com/messages/project-nodegoat/) or [![Join the chat at https://gitter.im/OWASP/NodeGoat](https://badges.gitter.im/Join%20Chat.svg)](https://gitter.im/OWASP/NodeGoat?utm_source=badge&utm_medium=badge&utm_campaign=pr-badge&utm_content=badge)

## Contributing

Please Follow [the contributing guide](CONTRIBUTING.md)

## Code Of Conduct (CoC)

This project is bound by a [Code of Conduct](CODE_OF_CONDUCT.md).

## Contributors

Here are the amazing [contributors](https://github.com/OWASP/NodeGoat/graphs/contributors) to the NodeGoat project.

## Supports

- Thanks to JetBrains for providing licenses to fantastic [WebStorm IDE](https://www.jetbrains.com/webstorm/) to build this project.

## License

Code licensed under the [Apache License v2.0.](http://www.apache.org/licenses/LICENSE-2.0)
