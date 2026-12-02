# Diseño de seguridad de NodeGoat (RetireEasy)

Fase 1 del proyecto final de Ciberseguridad (Universidad Galileo). La aplicación es OWASP NodeGoat, sobre el fork `Esaban17/NodeGoat`. NodeGoat es una app de entrenamiento vulnerable a propósito: este documento describe su diseño tal como está, no un diseño ideal.

**Cómo leer las citas.** Cada `archivo:línea` es del commit base `c5cb68a` (el `main` del fork antes de los cambios del proyecto). Se comprueba con `git show c5cb68a:<ruta> | sed -n '<línea>p'`. Cuando una celda cita varias líneas del mismo archivo, solo la primera cita lleva la ruta (`app/routes/session.js:54-57`, `:191-198`). Las citas apuntan al commit y no a los archivos vivos porque el proyecto los cambia: `Dockerfile` y `docker-compose.yml` pasan a `infra/` (grupo G1) y se endurecen después (G4), y las correcciones de `app/` y `server.js` (G5 a G8) desplazan líneas. `H1` a `H8` son los hallazgos candidatos y `G#` el grupo de trabajo que corrige cada uno: se corrigieron H1 a H5, y H6, H7 y H8 quedan abiertos. El detalle está en `security/remediacion.md`.

## Arquitectura

NodeGoat es una aplicación web renderizada en el servidor: no tiene SPA ni API JSON. El navegador recibe HTML de Swig y carga jQuery, Bootstrap y Morris vendorizados (`app/views/layout.html:111-119`). Todo el servidor es un único proceso Node.js con Express, que habla con una base MongoDB en otro contenedor.

![Arquitectura y despliegue de NodeGoat](img/arquitectura.svg)

### Componentes

Las versiones son las resueltas en `package-lock.json`; `package.json` declara rangos.

| Componente | Tecnología | Qué hace | Evidencia |
|---|---|---|---|
| Navegador | HTML + jQuery, Bootstrap y Morris | Muestra las páginas y envía formularios | `app/views/layout.html:111-119` |
| Servidor web | Node.js, Express 4.16.4 (`package.json:13`) | Un solo proceso; escucha en HTTP, sin TLS; puerto `PORT` o 4000 | `server.js:15`, `:144-147`; `config/env/all.js:2`; la variante HTTPS está comentada en `server.js:149-155` |
| Middlewares | body-parser 1.18.3, express-session 1.15.6, serve-favicon, marked 0.3.5 | JSON y urlencoded; sesión; estáticos; Markdown de los memos | `server.js:68`, `:71-75`, `:78-102`, `:121`, `:126-129` |
| Rutas | `app/routes/*.js` | Registra las rutas y sus handlers: sesión, perfil, contribuciones, beneficios, allocations, memos, research y tutorial | `app/routes/index.js:11-83` |
| Plantillas | Swig 1.4.2 vía consolidate 0.14.5 | Renderiza `app/views/*.html` con `autoescape` desactivado | `server.js:116-118`, `:135-142` |
| Sesiones | express-session 1.15.6 con MemoryStore | La sesión vive en la memoria del proceso: `server.js` no define `store` y el paquete usa MemoryStore por defecto | `server.js:78-102`; `express-session@1.15.6/index.js:99` y `express-session@1.15.6/session/cookie.js:28` |
| Capa de datos | `app/data/*-dao.js` sobre el driver `mongodb` 2.2.36 (`package.json:18`) | Un DAO por área funcional; el driver se conecta con `MONGODB_URI` | `server.js:30`; `config/env/all.js:3` |
| Configuración | `config/config.js` | Mezcla `all.js` con el archivo de `NODE_ENV` (por defecto `development`) e imprime toda la configuración al arrancar | `config/config.js:5-13` |
| Research proxy | needle 2.2.4 (`package.json:19`) | Pide una URL que llega en la query y devuelve el cuerpo | `app/routes/research.js:15-27` |
| Base de datos | MongoDB 4.4 en su propio contenedor | Base `nodegoat` con `users`, `allocations`, `contributions`, `memos` y `counters` | `docker-compose.yml:13-17`; `artifacts/db-reset.js:71-77` |
| Servicios externos | Yahoo Finance (por defecto) y Khan Academy | Destino del research proxy y del enlace Learning Resources | `app/views/research.html:17`; `app/views/layout.html:62` |

### Despliegue

La aplicación solo corre en contenedores propios: en la máquina del equipo o en el runner de CI (el enunciado prohíbe exponerla). `package.json:37` la levanta con `docker-compose up`.

| Elemento | Estado base (`c5cb68a`) | Evidencia |
|---|---|---|
| Servicio `web` | Se construye con `build: .`. Recibe `MONGODB_URI=mongodb://mongo:27017/nodegoat` y `NODE_ENV` sin valor (hereda del host; si no existe, `config.js` usa `development`) | `docker-compose.yml:5-8`; `config/config.js:5` |
| Arranque de `web` | Espera a que Mongo acepte conexiones con `nc`, ejecuta `node artifacts/db-reset.js` y después `npm start` | `docker-compose.yml:9` |
| Servicio `mongo` | Imagen `mongo:4.4`, `user: mongodb`, `expose: 27017`. No define volúmenes, credenciales ni autenticación | `docker-compose.yml:13-17` |
| Puertos | El 4000 del contenedor web se publica como `4000:4000`, en todas las interfaces del host. El 27017 de Mongo no se publica: solo lo ve la red de compose | `docker-compose.yml:10-11`, `:16-17`; `Dockerfile:18` |
| Imagen | Dos etapas `FROM node:12-alpine`, sin digest; `npm install --production --no-cache`; `USER node`; sin `HEALTHCHECK` ni `CMD` | `Dockerfile:1`, `:5`, `:7`, `:17` |
| Contenido de la imagen | `COPY --chown=node . $WORKDIR` copia todo el contexto, incluida la llave privada `artifacts/cert/server.key`, porque `.dockerignore` no la excluye | `Dockerfile:13`; `.dockerignore:1-6`; `artifacts/cert/server.key:1` |
| Datos persistentes | Ninguno. No hay volúmenes, y `db-reset.js` borra las cinco colecciones y vuelve a sembrar `users`, `allocations` y `counters` en cada arranque | `artifacts/db-reset.js:79-81`, `:84-131` |

### Superficie HTTP

Todas las entradas llegan por HTTP: query, formularios urlencoded y JSON (`server.js:71-75`). Las rutas protegidas solo comprueban que exista una sesión.

| Ruta | Método | Acceso | Handler | Registro |
|---|---|---|---|---|
| `/` | GET | redirige a `/login` si no hay sesión | `app/routes/session.js:256-274` | `app/routes/index.js:30` |
| `/login` | GET, POST | público | `app/routes/session.js:44-51`, `:53-119` | `app/routes/index.js:33-34` |
| `/signup` | GET, POST | público | `app/routes/session.js:125-136`, `:189-254` | `app/routes/index.js:37-38` |
| `/logout` | GET | público | `app/routes/session.js:121-123` | `app/routes/index.js:41` |
| `/dashboard` | GET | `isLoggedIn` | `app/routes/session.js:256-274` | `app/routes/index.js:44` |
| `/profile` | GET, POST | `isLoggedIn` | `app/routes/profile.js:13-38`, `:40-107` | `app/routes/index.js:47-48` |
| `/contributions` | GET, POST | `isLoggedIn` | `app/routes/contributions.js:12-26`, `:28-76` | `app/routes/index.js:51-52` |
| `/benefits` | GET, POST | `isLoggedIn`, sin `isAdmin` | `app/routes/benefits.js:13-27`, `:29-54` | `app/routes/index.js:55-56` |
| `/allocations/:userId` | GET | `isLoggedIn` | `app/routes/allocations.js:11-31` | `app/routes/index.js:63` |
| `/memos` | GET, POST | `isLoggedIn` | `app/routes/memos.js:19-33`, `:11-17` | `app/routes/index.js:66-67` |
| `/learn` | GET | `isLoggedIn` | inline: `res.redirect(req.query.url)` | `app/routes/index.js:70-73` |
| `/research` | GET | `isLoggedIn` | `app/routes/research.js:12-34` | `app/routes/index.js:76` |
| `/tutorial`, `/tutorial/<página>` | GET | público | `app/routes/tutorial.js:8-37` | `app/routes/index.js:79` |
| Estáticos (`/vendor`, `/js`, `/images`) | GET | público | `express.static(app/assets)` | `server.js:121` |

## DFD

Los dos DFD están en un modelo de OWASP Threat Dragon v2 (`security/threat-model/nodegoat.json`) y los SVG de este documento se dibujan con las mismas coordenadas del modelo. El diagrama de arquitectura no forma parte del modelo. El nivel 0 muestra el sistema como un solo proceso. El nivel 1 abre los procesos de Express, los dos almacenes y los flujos. Cada flujo lleva su protocolo y su dato.

### Nivel 0 (contexto)

![DFD nivel 0](img/dfd_nivel0.svg)

Los actores son el Empleado, el Administrador, el Sitio externo del research proxy (por defecto Yahoo Finance, `app/views/research.html:17`) y Khan Academy (`app/views/layout.html:62`). La caja punteada es el sistema: los contenedores web y mongo de docker compose (`docker-compose.yml:3-17`).

`/learn` no hace que el servidor contacte a Khan Academy: responde un 302 y es el navegador quien sigue la redirección (`app/routes/index.js:70-73`). Por eso el flujo G04 sale del Empleado y no del sistema. El destino del 302 lo elige quien arma la URL (open redirect): HTTPS solo está garantizado para el enlace legítimo del menú.

### Nivel 1 (componentes)

![DFD nivel 1](img/dfd_nivel1.svg)

**Elementos.** Las claves (columna ID) son las que usa el modelo de amenazas para colgar cada amenaza de un elemento o de un flujo.

| ID | Tipo | Zona | Qué es | Evidencia |
|---|---|---|---|---|
| EMP | Actor | Internet (clientes) | Empleado autenticado; las cuentas semilla `user1` y `user2` están en `artifacts/db-reset.js:22-37` | `artifacts/db-reset.js:12-37` |
| ADM | Actor | Internet (clientes) | Usuario con `isAdmin`; tras el login va a `/benefits` | `artifacts/db-reset.js:20`; `app/routes/session.js:117` |
| SES | Proceso | Contenedor web | Sesión y autenticación: login, registro, logout y los middlewares `isLoggedIn` e `isAdmin`; valida contra `UserDAO` | `app/routes/session.js:25-42`, `:53-119`, `:121-123`, `:189-254`; `server.js:78-102` |
| BIZ | Proceso | Contenedor web | Módulos de negocio: perfil, contribuciones, allocations, beneficios, memos y la redirección `/learn` | `app/routes/index.js:47-73` |
| RES | Proceso | Contenedor web | Research proxy: pide con needle la URL de la query y devuelve el cuerpo | `app/routes/research.js:12-34` |
| SWG | Proceso | Contenedor web | Motor Swig: convierte el contexto de cada ruta en HTML, sin autoescape | `server.js:116-118`, `:135-142` |
| MEM | Almacén | Contenedor web | MemoryStore de sesiones: guarda el `userId` de cada sesión en memoria | `server.js:78-102`; `app/routes/session.js:116` |
| DB | Almacén | Contenedor mongo | MongoDB: `users`, `allocations`, `contributions`, `memos` y `counters` | `artifacts/db-reset.js:71-77`; `docker-compose.yml:14` |
| EXT | Actor | Internet saliente | Sitio externo que contacta needle; por defecto Yahoo Finance | `app/views/research.html:17`; `app/routes/research.js:15` |
| KHA | Actor | Internet (terceros), fuera de las cajas | Khan Academy, destino del enlace Learning Resources. Solo la contacta el navegador, por eso no está en la caja de TB3 | `app/views/layout.html:62`; `app/routes/index.js:70-73` |

**Flujos.** El cruce de límite indica cuál de los TB1 a TB3 atraviesa cada flujo (ver la sección siguiente).

| ID | Origen ↔ destino | Protocolo | Dato | Cifrado | Cruce |
|---|---|---|---|---|---|
| F01 | EMP ↔ SES | HTTP, urlencoded | `userName` y `password` del login y datos del registro (`app/routes/session.js:54-57`, `:191-198`) ↔ cookie `connect.sid` y redirección (`app/routes/session.js:116-117`) | No | TB1 |
| F02 | ADM ↔ SES | HTTP, urlencoded | Igual que F01; el admin es redirigido a `/benefits` (`app/routes/session.js:117`) | No | TB1 |
| F03 | EMP ↔ BIZ | HTTP, formulario o query, con cookie | Perfil con `ssn`, `dob`, `address`, `bankAcc` y `bankRouting` (`app/routes/profile.js:42-50`); contribuciones (`app/routes/contributions.js:32-34`); `userId` y `threshold` (`app/routes/allocations.js:16-21`); memos (`app/routes/memos.js:13`); `url` de `/learn` (`app/routes/index.js:72`) ↔ HTML o 302 | No | TB1 |
| F04 | ADM ↔ BIZ | HTTP, formulario, con cookie | `userId` y `benefitStartDate` (`app/routes/benefits.js:30-33`) ↔ HTML | No | TB1 |
| F05 | EMP ↔ RES | HTTP, query | `url` y `symbol` (`app/routes/research.js:14-15`) ↔ cuerpo del sitio externo sin filtrar, como `text/html` (`app/routes/research.js:18-27`) | No | TB1 |
| F06 | EMP → KHA | HTTPS solo en el enlace del menú | El navegador sigue el 302 de `/learn` (`app/routes/index.js:72`). El destino lo controla el cliente (open redirect, AM-03): con otra URL el navegador va adonde diga el enlace | Solo en el enlace legítimo del menú (`app/views/layout.html:62`) | Ninguno: no pasa por el contenedor web y Khan Academy queda fuera de las cajas |
| F07 | SES ↔ SWG | En proceso | Contexto de `login`, `signup` y `dashboard` ↔ HTML (`app/routes/session.js:45-50`, `:82-89`, `:126-135`, `:239-242`, `:269-272`) | No aplica | Ninguno |
| F08 | BIZ ↔ SWG | En proceso | Contexto de `profile`, `contributions`, `allocations`, `benefits` y `memos` ↔ HTML (por ejemplo `app/routes/profile.js:33-36`, `app/routes/memos.js:27-31`) | No aplica | Ninguno |
| F09 | SES ↔ MEM | En proceso (memoria) | `req.session.userId` (`app/routes/session.js:37`, `:116`), `regenerate` (`:234`) y `destroy` (`:122`) | No aplica | Ninguno |
| F10 | SES → BIZ | En proceso | Decisión de `isLoggedIn` e `isAdmin` encadenada en las rutas (`app/routes/index.js:44-76`; `app/routes/session.js:25-42`) | No aplica | Ninguno |
| F11 | SES ↔ DB | MongoDB, TCP 27017 | `users` con usuario y contraseña (`app/data/user-dao.js:25`, `:91-93`), `counters` (`app/data/user-dao.js:110-119`) y `allocations` (`app/routes/session.js:20`) | No | TB2 |
| F12 | BIZ ↔ DB | MongoDB, TCP 27017 | `users` con el perfil (`app/data/profile-dao.js:78-82`, `:94-110`; `app/data/benefits-dao.js:16-30`), `contributions` (`app/data/contributions-dao.js:28-34`), `allocations` (`app/data/allocations-dao.js:86`) y `memos` (`app/data/memos-dao.js:23`, `:28-30`) | No | TB2 |
| F13 | RES ↔ EXT | HTTP o HTTPS, needle | `url + symbol` ↔ cuerpo de la respuesta (`app/routes/research.js:15-16`) | Según la URL que elija el cliente | TB3 |
| F14 | RES ↔ SWG | En proceso | Sin `symbol` en la query, contexto de `research` ↔ HTML del formulario (`app/routes/research.js:31-33`) | No aplica | Ninguno |

### Límites de confianza

Los diagramas dibujan cuatro zonas con cajas punteadas. Los tres límites son los cruces entre la zona del contenedor web y cada una de las otras tres, y cada una de esas tres cajas lleva el nombre de su límite. Cada flujo cruza como máximo uno. Khan Academy queda fuera de las cajas: solo la contacta el navegador (F06), así que no está detrás de ningún límite del servidor.

| Límite | Separa | Flujos que lo cruzan | Controles que hay hoy | Evidencia |
|---|---|---|---|---|
| TB1 | Internet ↔ contenedor web | F01 a F05 | Solo sesión por cookie y `isLoggedIn`. No hay TLS, ni protección CSRF, ni cabeceras de seguridad. Todo lo que llega (query, body, cabeceras, cookies) es no confiable. El 4000 se publica en todas las interfaces | `server.js:38-65`, `:78-102`, `:104-113`, `:144-147`; `app/routes/index.js:44-76`; `docker-compose.yml:10-11` |
| TB2 | Contenedor web ↔ contenedor mongo (red Docker) | F11, F12 | Solo la red de compose: Mongo no publica su puerto, pero la URI no lleva credenciales y compose no configura autenticación ni TLS. Cualquier código del contenedor web llega al puerto 27017; el SSRF de F13 permitiría apuntar a hosts de esa red, como `mongo` | `docker-compose.yml:8`, `:13-17`; `app/routes/research.js:15-16` |
| TB3 | Contenedor web ↔ Internet saliente | F13 | Ninguno. No hay lista de destinos permitidos y el cuerpo de la respuesta se reenvía al cliente sin filtrar. `/learn` redirige a cualquier URL, aunque ese salto lo hace el navegador (F06) | `app/routes/research.js:15-27`; `app/routes/index.js:70-73` |

### Cómo se regenera

```bash
bash security/threat-model/tools/generar.sh
```

El script necesita solo `python3` (3.9 o superior) y reescribe `security/threat-model/nodegoat.json` y los tres SVG de `security/diseño/img/`. Los diagramas se definen en `security/threat-model/tools/dfd.py`, el dibujo en `render.py` y los datos del modelo en `data.py`. El resultado es determinista: ejecutarlo dos veces no cambia ningún byte. Para abrir el modelo, Threat Dragon (escritorio) → "Open an existing threat model" → `nodegoat.json`; las amenazas STRIDE se añaden en `tools/data.py` y se vuelve a ejecutar el script.

## Clasificación de datos

NodeGoat no procesa pagos con tarjeta. Maneja credenciales (`app/data/user-dao.js:25`), datos personales y financieros del perfil (`app/data/profile-dao.js:53-65`) y datos de un plan de ahorro para el retiro (`app/data/contributions-dao.js:21-26`). Los cuatro niveles son:

| Nivel | Criterio | Tratamiento esperado | Ejemplo en NodeGoat |
|---|---|---|---|
| Restringido | Su divulgación o alteración causa daño grave y directo a una persona o a la aplicación: credenciales, identificadores fiscales y financieros, secretos | Hash o cifrado, acceso mínimo, nunca en logs ni en el repositorio | `password` (`app/data/user-dao.js:25`), `ssn` y `bankAcc` (`app/data/profile-dao.js:62`, `:56`), `cookieSecret` (`config/env/all.js:8`) |
| Confidencial | Datos personales o financieros de un empleado que solo él y los roles autorizados deben ver | Acceso por dueño o rol, cifrado en tránsito | `dob` y `address` (`app/data/profile-dao.js:65`, `:53`), contribuciones (`app/data/contributions-dao.js:21-26`) |
| Interno | Información de uso interno, visible solo para usuarios autenticados | Acceso autenticado | Memos (`app/data/memos-dao.js:18-21`) |
| Público | Se puede ver sin autenticarse | Sin restricción | Páginas del tutorial (`app/routes/tutorial.js:8-37`) |

| Dato | Nivel | Dónde vive | Flujos | Protección hoy |
|---|---|---|---|---|
| Credenciales: `userName` y `password` | Restringido | Colección `users` (`app/data/user-dao.js:20-25`); semillas en `artifacts/db-reset.js:15-18`, `:23-27`, `:31-35` | F01, F02, F11 | Sin protección: la contraseña se guarda y se compara en texto plano (`app/data/user-dao.js:25`, `:61`) y la política acepta de 1 a 20 caracteres cualquiera (`app/routes/session.js:144`). Viaja por HTTP (`server.js:144-147`) y `artifacts/db-reset.js:98-99` la imprime en el log |
| ID de sesión (`connect.sid`) | Restringido | Cookie del navegador; la sesión con el `userId` en la MemoryStore (`app/routes/session.js:116`; `server.js:78-102`) | F01 a F05, F09 | Se emite sin regenerar al iniciar sesión (`app/routes/session.js:116`). `HttpOnly` por defecto; sin `SameSite` ni `Secure`. Viaja por HTTP |
| Número de seguro social, cuenta bancaria y ruta bancaria (`ssn`, `bankAcc`, `bankRouting`) | Restringido | Colección `users` (`app/data/profile-dao.js:56`, `:59`, `:62`; `$set` en `:78-82`) | F03, F08, F12 | En claro. El cifrado que existía está comentado (`app/data/profile-dao.js:15-40`, `:67-76`). Viaja por HTTP |
| Fecha de nacimiento, dirección, nombre, apellido y correo (`dob`, `address`, `firstName`, `lastName`, `email`) | Confidencial | Colección `users` (`app/data/profile-dao.js:47`, `:50`, `:53`, `:65`; `app/data/user-dao.js:21-23`, `:34-36`) | F01, F03, F08, F11, F12 | En claro y por HTTP |
| Contribuciones (`preTax`, `afterTax`, `roth`) | Confidencial | Colección `contributions` (`app/data/contributions-dao.js:21-26`) | F03, F08, F12 | Se leen y se guardan con el `userId` de la sesión (`app/routes/contributions.js:13-15`), pero el valor pasa por `eval` (`app/routes/contributions.js:32-34`). Sin cifrar |
| Allocations (`stocks`, `funds`, `bonds`) | Confidencial | Colección `allocations` (`app/data/allocations-dao.js:22-27`; semillas en `artifacts/db-reset.js:113-121`) | F03, F08, F12 | La ruta toma el `userId` de la URL y no de la sesión (`app/routes/allocations.js:16-18`): cualquier usuario autenticado lee las de otro |
| Fecha de inicio de beneficios (`benefitStartDate`) | Confidencial | Colección `users` (`app/data/user-dao.js:24`; `app/data/benefits-dao.js:27-29`) | F04, F12 | La edita cualquier usuario autenticado (`app/routes/index.js:55-56`) |
| Memos | Interno | Colección `memos` (`app/data/memos-dao.js:18-21`) | F03, F08, F12 | No guardan autor: todos los usuarios autenticados leen todos (`app/data/memos-dao.js:28-30`). Se muestran como Markdown con `marked` y `sanitize: true` (`server.js:126-128`) y Swig imprime esa salida sin escape (`app/views/memos.html:31`; `server.js:135-142`); marked 0.3.5 tiene bypass conocidos de `sanitize` (GHSA-vfvf-mqq8-rwqc, GHSA-7px7-7xjx-hxm8) |
| Secretos de la aplicación: `cookieSecret`, `cryptoKey`, `zapApiKey` y la llave privada | Restringido | Repositorio e imagen: `config/env/all.js:8-9`, `config/env/development.js:6`, `config/env/test.js:6`, `artifacts/cert/server.key:1` | Ninguno (están en el código) | Embebidos en el repositorio; `config/config.js:12-13` imprime la configuración al arrancar y `Dockerfile:13` copia la llave a la imagen |
| Páginas de login, registro y tutorial y archivos estáticos | Público | `app/views`, `app/assets` (`app/routes/tutorial.js:8-37`; `server.js:121`) | F01 (GET) | No contienen datos de usuario |

Las tres cuentas semilla (`artifacts/db-reset.js:12-37`) son datos de demostración que el README del proyecto publica (`README.md:22-23`): para este repositorio no son secretos. El almacenamiento en texto plano de la primera fila vale igual para cualquier cuenta real que se registre por `/signup`.

## Requisitos ASVS

Requisitos de OWASP ASVS 4.0.3 (versión en español de la clase), de nivel 1 o 2. El ID y el texto están copiados tal cual del PDF `OWASP_Application_Security_Verification_Standard_4.0.3-es__5_.pdf`, con sus erratas (por ejemplo, «Content-Security-Polic» en V14.4.7). La columna Nivel es el nivel mínimo en que el PDF marca el requisito.

- **Estado en NodeGoat:** el de la línea base, en el commit `c5cb68a`. `H#`/`G#` indica qué hallazgo y qué grupo lo corrige.
- **Elementos del DFD:** claves del nivel 1 sobre las que se aplica el requisito. El modelo de amenazas las usa para colgar cada amenaza.
- **Verificación:** la etapa del pipeline (`secretos`, `sast`, `sca`, `iac`, `dast`) o regla que define el diseño del pipeline, o «revisión manual / pentest» cuando ninguna herramienta lo detecta. Los detectores marcados «esperado», incluidos los ID de ZAP, se confirman en la calibración del pipeline.

| ID | Requisito (texto del PDF) | Nivel | Estado en NodeGoat | Elementos del DFD | Verificación |
|---|---|---|---|---|---|
| V2.2.1 | Verifique que los controles anti-automatización son efectivos para mitigar las pruebas de credenciales filtradas, fuerza bruta y ataques de bloqueo de cuentas. Estos controles incluyen el bloqueo de las contraseñas filtradas más comunes, bloqueos suaves, limitación de velocidad, CAPTCHA, retrasos cada vez mayores entre intentos, restricciones de direcciones IP o restricciones basadas en riesgos, como la ubicación, el primer inicio de sesión en un dispositivo, los intentos recientes de desbloquear la cuenta o similares. Verifique que no sea posible realizar más de 100 intentos fallidos por hora en una sola cuenta. | L1 | No cumple. `POST /login` no limita intentos ni bloquea cuentas (`app/routes/session.js:53-119`) y `package.json:7-23` no incluye ninguna librería de límite de tasa | SES, F01 | Revisión manual / pentest |
| V2.4.1 | Verifique que las contraseñas se almacenan en un forma tal que resisten ataques sin conexión. Las contraseñas DEBERÁN usar hash con salto mediante una derivación de llave de una sola vía aprobada o función de hash de contraseña. Las funciones derivación de llave y hash de contraseñas toman una contraseña, una salto y un factor de costo como entradas al generar un hash de contraseña. (C6) | L2 | No cumple. La contraseña se guarda tal como llega (`app/data/user-dao.js:25`) y se compara con `===` (`app/data/user-dao.js:61`). `bcrypt-nodejs` está declarado (`package.json:8`, `app/data/user-dao.js:1`) pero solo se usa en código comentado (`app/data/user-dao.js:26-30`, `:62-66`). Queda como excepción documentada | DB, F11 | Revisión manual / pentest |
| V2.10.4 | Verifique que las contraseñas, las integraciones con bases de datos y sistemas de terceros, las semillas y los secretos internos y las claves de API se administran de forma segura y no se incluyen en el código fuente ni se almacenan en los repositorios de código fuente. Dicho almacenamiento DEBE resistir ataques fuera de línea. Se recomienda el uso de un almacén de claves de software seguro (L1), TPM de hardware o un HSM (L3) para el almacenamiento de contraseñas. | L2 | No cumple. `cookieSecret` y `cryptoKey` fijos en `config/env/all.js:8-9`; `zapApiKey` en `config/env/development.js:6` y `config/env/test.js:6`; llave privada en `artifacts/cert/server.key:1`. H3 / G6 | SES | `secretos` (Gitleaks) y `sast` (Semgrep, secreto embebido de express-session): esperado |
| V3.2.1 | Verifique que la aplicación genera un nuevo token de sesión en la autenticación de usuario. (C6) | L1 | No cumple en el login: asigna `req.session.userId` sin regenerar la sesión (`app/routes/session.js:116`; el arreglo está comentado en `:104-115`). El registro sí regenera (`app/routes/session.js:234`) | SES, F01, MEM | Revisión manual / pentest |
| V3.4.2 | Verifique que los tokens de sesión basados en cookies tienen el atributo 'HttpOnly' establecido. (C6) | L1 | Cumple por defecto: express-session 1.15.6 activa `HttpOnly` (`express-session@1.15.6/session/cookie.js:28`) y `GET /login` devuelve `Set-Cookie: connect.sid=…; Path=/; HttpOnly` (observado el 2026-12-02 en la instancia local). No está configurado en el código (`server.js:92-100` está comentado) | F01 a F05 | `dast` (ZAP baseline, alerta de cookie sin HttpOnly): esperado; hoy no dispara |
| V3.4.3 | Verifique que los tokens de sesión basados en cookies utilizan el atributo 'SameSite' para limitar la exposición a ataques de falsificación de solicitudes entre sitios. (C6) | L1 | No cumple. La misma cabecera no trae `SameSite` (ni `Secure`); `server.js:78-102` no define `cookie`. H5 / G8 | F01 a F05 | `dast` (ZAP baseline, regla 10054): esperado |
| V4.1.3 | Verifique que existe el principio de privilegios mínimos: los usuarios solo deben poder acceder a funciones, archivos de datos, direcciones URL, controladores, servicios y otros recursos, para los que poseen una autorización específica. Esto implica protección contra la suplantación y elevación de privilegios. (C7) | L1 | No cumple. `GET` y `POST /benefits` solo exigen `isLoggedIn` (`app/routes/index.js:55-56`). `isAdmin` existe (`app/routes/session.js:25-34`) pero no se usa, y el arreglo está comentado (`app/routes/index.js:57-60`); solo la vista oculta el menú (`app/views/layout.html:48-50`). Queda como excepción documentada | BIZ, F04, F10 | Revisión manual / pentest |
| V4.2.1 | Verifique que los datos confidenciales y las API están protegidos contra ataques de referencia insegura directa de objetos (IDOR; por sus siglas en inglés) dirigidos a la creación, lectura, actualización y eliminación de registros, como la creación o actualización del registro de otra persona, la visualización de los registros de todos o la eliminación de todos los registros. | L1 | No cumple. `/allocations/:userId` usa el `userId` de la URL (`app/routes/allocations.js:16-18`); el arreglo con la sesión está comentado (`app/routes/allocations.js:12-15`). Queda como excepción documentada | BIZ, F03 | Revisión manual / pentest |
| V4.2.2 | Verifique que la aplicación o el framework aplica un mecanismo anti-CSRF seguro para proteger la funcionalidad autenticada, y eficaz anti-automatización o anti-CSRF protege la funcionalidad no autenticada. | L1 | No cumple. El `require` de csurf y su middleware están comentados (`server.js:7`, `:104-113`); los formularios llevan un `_csrf` vacío (`app/views/login.html:117`, `app/views/profile.html:73`). Queda como excepción documentada | F01, F03, F04 | Revisión manual / pentest (la regla 10202 de ZAP, ausencia de token anti-CSRF, no lo detecta: los formularios llevan un campo `_csrf`, aunque vacío) |
| V5.1.5 | Verifique que las redirecciones y reenvíos de URL solo permiten destinos que aparecen en una lista de permitidos, o muestra una advertencia al redirigir a contenido potencialmente no confiable. | L1 | No cumple. `res.redirect(req.query.url)` sin lista de permitidos (`app/routes/index.js:70-73`). H7 (sin corregir) | BIZ, F03 | `sast` (`express-open-redirect` de `p/owasp-top-ten` y regla propia `nodegoat-open-redirect-request`) |
| V5.2.4 | Verifique que la aplicación evita el uso de eval() u otras características de ejecución de código dinámico. Cuando no hay alternativa, cualquier entrada de usuario debe sanitizarse, y ponerlo en sandbox antes de ejecutarse. | L1 | No cumple. `eval` sobre `req.body.preTax`, `afterTax` y `roth` (`app/routes/contributions.js:32-34`). H2 / G5 | BIZ, F03 | `sast` (`p/default` y regla propia `nodegoat-eval-request`) y pruebas de propiedades |
| V5.3.3 | Verifique que el escape de salida basado en contexto, preferiblemente automatizado - o en el peor de los casos, manual - protege contra XSS reflejado, almacenado y basado en DOM. (C4) | L1 | No cumple. Swig con `autoescape: false` (`server.js:135-142`): las variables se imprimen sin escape, por ejemplo `value="{{userName}}"` en el login (`app/views/login.html:110`; el `userName` viene del body, `app/routes/session.js:54-57`, `:83`) y los memos (`app/views/memos.html:31`; `marked` con `sanitize` en `server.js:126-128`). Queda como excepción documentada | SWG, F07, F08 | Revisión manual / pentest (el escaneo activo de ZAP es local, no corre en el pipeline) |
| V5.3.4 | Verifique que la selección de datos o las consultas de base de datos (por ejemplo, SQL, HQL, ORM, NoSQL) utilizan consultas parametrizadas, ORM, marcos de entidades o están protegidas de los ataques de inyección de base de datos. (C3) | L1 | No cumple. `$where` con el `threshold` interpolado (`app/data/allocations-dao.js:77-79`); el arreglo está comentado (`app/data/allocations-dao.js:63-76`). H6 (sin corregir) | BIZ, F12, DB | `sast` (regla propia `nodegoat-mongo-where-interpolation`) |
| V6.1.1 | Verifique que los datos privados regulados se almacenan cifrados mientras están en reposo, como información de identificación personal (PII), información personal confidencial o datos evaluados que puedan estar sujetos al RGPD de la UE. | L2 | No cumple. `ssn`, `dob`, `address`, `bankAcc` y `bankRouting` se guardan en claro en `users` (`app/data/profile-dao.js:53-65`; `$set` en `:78-82`); el cifrado está comentado (`app/data/profile-dao.js:15-40`, `:67-76`) | DB, F12 | Revisión manual / pentest |
| V7.1.1 | Verifique que la aplicación no registra las credenciales ni los detalles de pago. Los tokens de sesión solo deben almacenarse en registros de forma irreversible y hasheados. (C9, C10) | L1 | No cumple. `artifacts/db-reset.js:98-99` imprime cada usuario semilla con su contraseña cada vez que arranca el contenedor (`docker-compose.yml:9`), y `config/config.js:12-13` imprime toda la configuración, incluidos `cookieSecret` y `cryptoKey` (`config/env/all.js:8-9`) | SES | Revisión manual |
| V7.1.3 | Verifique que la aplicación registra eventos relevantes para la seguridad, incluidos los eventos de autenticación correctos y con errores, los errores de control de acceso, los errores de deserialización y los errores de validación de entrada. (C5, C7) | L2 | No cumple. Los únicos registros son el usuario inexistente (`app/routes/session.js:64`), las redirecciones a login sin identificar al usuario (`app/routes/session.js:31`, `:40`, `:260`), un registro inválido sin datos (`app/routes/session.js:248`) y los errores no controlados, con su mensaje y su pila pero sin usuario (`app/routes/error.js:7-8`). No se registran los logins correctos ni las contraseñas inválidas (`app/routes/session.js:90-98`, `:116`), y un cambio de perfil solo deja «Updated user profile» sin usuario (`app/data/profile-dao.js:85`) | SES, BIZ | Revisión manual / pentest |
| V7.3.1 | Verifique que todos los componentes de registro codifiquen adecuadamente los datos para evitar la inyección de registros. (C9) | L2 | No cumple. `console.log("Error: attempt to login with invalid user: ", userName)` registra el `userName` sin codificar (`app/routes/session.js:64`); el arreglo está comentado (`app/routes/session.js:66-80`) | SES | Revisión manual / pentest |
| V7.4.1 | Verifique que se muestra un mensaje genérico cuando se produce un error inesperado o sensible a la seguridad, potencialmente con un identificador único que el personal de soporte técnico puede usar para investigar. (C10) | L1 | No cumple. El login responde con mensajes distintos, «Invalid username» e «Invalid password» (`app/routes/session.js:60-61`, usados en `:85` y `:94`), lo que permite enumerar usuarios; el mensaje genérico (`:59`) no se usa y el arreglo está comentado (`:86-87`, `:95-96`). Los errores no controlados llegan al cliente con su mensaje: `{{error}}` (`app/views/error-template.html:11`; `app/routes/error.js:10-12`) | SES, F01, SWG | Revisión manual / pentest |
| V9.1.1 | Verifique que TLS se utilice para toda la conectividad del cliente y que no recurra a comunicaciones inseguras o no cifradas. (C8) | L1 | No cumple; es una excepción de diseño porque el despliegue es solo local. El servidor escucha en HTTP (`server.js:144-147`); la variante HTTPS está comentada (`server.js:149-155`) y compose publica el 4000 sin TLS (`docker-compose.yml:10-11`) | F01 a F05 | Revisión manual de diseño (ZAP baseline corre sobre HTTP en localhost, así que no lo mide) |
| V12.6.1 | Verifique que el servidor web o de aplicaciones está configurado con una lista de permisos de recursos o sistemas a los que el servidor puede enviar solicitudes o cargar datos o archivos. | L1 | No cumple. `needle.get(req.query.url + req.query.symbol)` sin lista de destinos (`app/routes/research.js:15-16`); la URL base llega en un campo oculto que el cliente controla (`app/views/research.html:17`). Queda como excepción documentada | RES, F13 | `sast` (regla propia `nodegoat-ssrf-request-url`; queda en la línea base) y pentest |
| V14.2.1 | Verifique que todos los componentes estén actualizados, preferiblemente utilizando un comprobador de dependencias durante el tiempo de compilación. (C2) | L1 | No cumple. `npm audit --package-lock-only --omit=dev` (ejecutado el 2026-12-02 sobre `package-lock.json`): 52 vulnerabilidades en runtime, 17 críticas y 25 altas. La imagen base es `node:12-alpine` (`Dockerfile:1`, `:7`), sin soporte. H4 / G7 y H1 / G4; H8 (sin corregir) y el resto queda en la línea base | SES, BIZ, RES, SWG | `sca` (gate de Grype con `--fail-on critical --only-fixed` sobre el SBOM de las dependencias npm) y Dependabot; `iac` (Trivy sobre la imagen: su gate solo cubre paquetes del SO, `--pkg-types os`, y el reporte completo lista también las librerías npm) |
| V14.3.3 | Verifique que los encabezados HTTP o cualquier parte de la respuesta HTTP no exponen información detallada de la versión de los componentes del sistema. | L1 | No cumple. `GET /login` devuelve `X-Powered-By: Express` (observado el 2026-12-02); `app.disable("x-powered-by")` está comentado (`server.js:42`). H5 / G8 | F01 a F05 | `dast` (ZAP baseline, regla 10037): esperado |
| V14.4.4 | Verifique que todas las respuestas contienen un encabezado X-Content-Type-Options: nosniff. | L1 | No cumple. La respuesta no trae `X-Content-Type-Options`; el `require` y el middleware de `dont-sniff-mimetype` están comentados (`server.js:14`, `:63-64`). H5 / G8 | F01 a F05 | `dast` (ZAP baseline, regla 10021): esperado |
| V14.4.7 | Verifique que el contenido de una aplicación web no se puede incrustar en un sitio de terceros de forma predeterminada y que la inserción de los recursos exactos solo se permite cuando sea necesario mediante el uso adecuado de Content-Security-Polic: frame-ancestors y encabezados de respuesta X-Frame-Options. | L1 | No cumple. La respuesta no trae `X-Frame-Options` ni CSP; `helmet.frameguard()` está comentado (`server.js:44-45`). H5 / G8 | F01 a F05 | `dast` (ZAP baseline, regla 10020): esperado |

**Observación en la instancia local (2026-12-02, `GET /login` sobre la app original).** Cabeceras de la respuesta: `X-Powered-By: Express` y `Set-Cookie: connect.sid=…; Path=/; HttpOnly`. No aparecen `X-Content-Type-Options`, `X-Frame-Options`, `Content-Security-Policy`, `Strict-Transport-Security` ni `SameSite`. Es la evidencia de las filas V3.4.2, V3.4.3, V14.3.3, V14.4.4 y V14.4.7.

## Alcance y supuestos

- **Dentro del modelo:** la aplicación (Express, Swig, sesiones), su base MongoDB, los dos contenedores de docker compose y los dos destinos externos de la app (el sitio del research proxy y Khan Academy).
- **Fuera del modelo:** el host Docker y el runner de CI, el proxy corporativo con inspección TLS, y las instancias de Dependency-Track y DefectDojo. No son parte de la aplicación; el pipeline las trata aparte.
- **No son flujos del modelo:** las páginas del tutorial y los archivos estáticos, porque no llevan datos de usuario (`app/routes/tutorial.js:8-37`; `server.js:121`).
- **Estado base:** todo lo descrito es el estado de `c5cb68a`. Al corregirse los hallazgos (H1 a H8) cambian las líneas citadas y las filas correspondientes de la tabla ASVS pasan a cumplirse; el estado final se documenta en `security/remediacion.md`.
- **Instancia de referencia:** la observación de cabeceras se hizo contra la instancia local del propio equipo; no se escaneó ningún sistema de terceros.
