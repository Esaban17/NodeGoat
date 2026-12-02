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
  Flujos    F01 … F14 (tabla de flujos en security/diseño/diseño.md)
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
#   escenario   cómo ocurre, con archivo:línea del commit base c5cb68a (va a `description`)
#   impacto     Alto | Medio | Bajo
#   prob        Alta | Media | Baja
#   respuesta   Mitigar | Aceptar | Transferir | Eliminar
#   mitigacion  qué se hace (va a `mitigation`, no puede estar vacío)
#   estado      Open | Mitigated | NotApplicable
#   asvs        lista de ID de la tabla ASVS de diseño.md, p. ej. ["V5.2.4"] (obligatoria desde G3)
#   control     SAST | SCA | IaC | DAST | secretos | revisión manual / pentest (obligatorio desde G3)
#               (se pueden combinar con «+»; `secretos` es el job de Gitleaks)
# `asvs` y `control` se añaden al final de `mitigation`.
#
# Claves extra que dfd.py ignora; las usa la matriz de trazabilidad de amenazas.md:
#   hallazgo    H1…H8 que corrige (con «(parcial)» si solo reduce la amenaza); "" si ninguno
#   traza       "corregida en G#" | "línea base" | "pentest"
#   verifica    qué job o regla del pipeline lo verifica (texto de la columna Verificación de diseño.md)
#   nota        (opcional) riesgo residual o detalle de la columna Nota
#
# Criterios. Impacto Alto: ejecución de código en el servidor o en la base, lectura o cambio de datos de
# otros usuarios a escala, toma de cuentas privilegiadas o caída de la aplicación. Medio: afecta a un
# usuario o a una función, o expone datos no restringidos. Bajo: ayuda a otro ataque sin daño directo.
# Probabilidad Alta: lo hace cualquier usuario, incluido uno recién registrado en /signup, con un
# navegador o curl. Media: necesita una condición más (víctima con sesión, posición en la red, otra
# falla). Baja: necesita acceso privilegiado o encadenar varias condiciones. Se califica la app como la
# describe el DFD (expuesta a sus usuarios), no por correr solo en local.
# Todas las amenazas están Open: el modelo describe el commit base c5cb68a, antes de G4–G8. H6, H7 y H8 no se corrigieron (ADR alcance-cinco-correcciones).
AMENAZAS = [
    # ------------------------------------------------------------ S · Suplantación
    dict(id="AM-01", elem="SES", stride="Spoofing",
         titulo="Sesión sin regenerar al iniciar sesión (fijación de sesión)",
         escenario="Un atacante obtiene un `connect.sid` anónimo (cada petición sin cookie crea una sesión: "
                   "`server.js:84-85`) y consigue que la víctima lo use, por ejemplo desde una red sin TLS. "
                   "El login solo guarda `userId` en esa misma sesión (`app/routes/session.js:116`; el "
                   "`regenerate` está comentado en `app/routes/session.js:104-115`), así que el atacante, con "
                   "el mismo ID, entra como la víctima, incluido el administrador.",
         impacto="Alto", prob="Media", respuesta="Mitigar",
         mitigacion="Llamar a `req.session.regenerate()` antes de guardar `userId`, como ya hace el registro "
                    "(`app/routes/session.js:234`) y como indica el comentario de "
                    "`app/routes/session.js:104-115`; añadir `cookie.secure` cuando haya TLS.",
         estado="Open", asvs=["V3.2.1"], control="revisión manual / pentest",
         hallazgo="", traza="pentest",
         verifica="Revisión manual / pentest (fijación de sesión)"),
    dict(id="AM-02", elem="F01", stride="Spoofing",
         titulo="Fuerza bruta y credenciales por defecto en el login",
         escenario="Un atacante envía miles de `POST /login` contra `admin`, `user1` o `user2` sin que nada lo "
                   "frene: no hay límite de intentos ni bloqueo (`app/routes/session.js:53-119`) ni una "
                   "librería de límite de tasa (`package.json:7-23`). Las contraseñas semilla están publicadas "
                   "(`README.md:22-23`), se resiembran en cada arranque (`artifacts/db-reset.js:12-37`) y la "
                   "política acepta cualquier texto de 1 a 20 caracteres (`app/routes/session.js:144`). Se "
                   "modela sobre el flujo F01 porque el ataque son las credenciales que viajan por él: SES las "
                   "recibe igual sin importar quién o cuántas veces las envíe.",
         impacto="Alto", prob="Alta", respuesta="Mitigar",
         mitigacion="Limitar los intentos fallidos por cuenta y por IP (retardo creciente o bloqueo "
                    "temporal), rechazar contraseñas débiles o filtradas, cambiar las contraseñas semilla en "
                    "cualquier despliegue real y registrar los fallos (AM-09).",
         estado="Open", asvs=["V2.2.1"], control="revisión manual / pentest",
         hallazgo="", traza="pentest",
         verifica="Revisión manual / pentest (intentos repetidos contra `POST /login`)"),
    dict(id="AM-03", elem="BIZ", stride="Spoofing",
         titulo="Open redirect de /learn usado para phishing",
         escenario="Un atacante envía a un empleado con sesión activa el enlace "
                   "`/learn?url=https://evil.example/`, que lleva el dominio real de la app. `/learn` responde "
                   "`res.redirect(req.query.url)` sin comprobar el destino (`app/routes/index.js:70-73`) y el "
                   "navegador llega a una copia falsa del login que roba sus credenciales. El enlace "
                   "legítimo apunta a Khan Academy (`app/views/layout.html:62`).",
         impacto="Medio", prob="Media", respuesta="Mitigar",
         mitigacion="Redirigir solo a destinos de una lista de permitidos (hoy un único enlace, el de Khan "
                    "Academy) y mandar cualquier otra URL a `/dashboard` (H7). No se corrige en este proyecto: queda "
                    "como excepción documentada (regla 10028 de ZAP en WARN) y como caso del pentest.",
         estado="Open", asvs=["V5.1.5"], control="SAST",
         hallazgo="H7", traza="línea base",
         verifica="`sast`: `express-open-redirect` (`p/owasp-top-ten`) y regla propia "
                  "`nodegoat-open-redirect-request` (esperado)"),
    # ------------------------------------------------------------ T · Manipulación
    dict(id="AM-04", elem="BIZ", stride="Tampering",
         titulo="Inyección de código con eval en las contribuciones",
         escenario="Un usuario autenticado, incluso uno recién registrado en `/signup`, envía "
                   "`preTax=process.exit(1)` o `while(true){}` a `POST /contributions`. El servidor pasa "
                   "`req.body.preTax`, `afterTax` y `roth` a `eval` (`app/routes/contributions.js:32-34`) y "
                   "ejecuta el código con los privilegios del proceso: puede leer la configuración, conectarse "
                   "a MongoDB sin credenciales (`docker-compose.yml:8`) o terminar el proceso.",
         impacto="Alto", prob="Alta", respuesta="Mitigar",
         mitigacion="No evaluar la entrada: convertirla con `toPercent()`, que solo acepta `^\\d{1,2}$` "
                    "(G5, H2). La corrección añade al pipeline pruebas de propiedades de `toPercent()`; la "
                    "regla propia `nodegoat-eval-request` sigue como control.",
         estado="Open", asvs=["V5.2.4"], control="SAST",
         hallazgo="H2", traza="corregida en G5",
         verifica="`sast`: `p/default` y regla propia `nodegoat-eval-request` (esperado) y pruebas de "
                  "propiedades de `toPercent()`"),
    dict(id="AM-05", elem="F12", stride="Tampering",
         titulo="Inyección NoSQL/SSJS con $where en allocations",
         escenario="Un usuario autenticado envía `threshold=1'; return 1 == '1` a `GET /allocations/2` y "
                   "recibe las allocations de todos, o `threshold=0';while(true){}'` y la consulta no "
                   "termina (los dos ejemplos del comentario de `app/data/allocations-dao.js:67-68`). El "
                   "`threshold` se interpola en un `$where` que MongoDB ejecuta como JavaScript "
                   "(`app/data/allocations-dao.js:77-79`); el arreglo con `parseInt` está comentado "
                   "(`app/data/allocations-dao.js:63-76`).",
         impacto="Alto", prob="Alta", respuesta="Mitigar",
         mitigacion="Validar el umbral con `toThreshold()` (entero de 0 a 99) y consultar con "
                    "`{userId, stocks: {$gt: n}}`, sin `$where` (H6). No se corrige en este proyecto: la regla "
                    "propia `nodegoat-mongo-where-interpolation` lo mantiene visible en el SAST y es caso "
                    "del pentest.",
         estado="Open", asvs=["V5.3.4"], control="SAST",
         hallazgo="H6", traza="línea base",
         verifica="`sast`: regla propia `nodegoat-mongo-where-interpolation` (esperado)"),
    dict(id="AM-06", elem="SWG", stride="Tampering",
         titulo="XSS almacenado en los memos",
         escenario="Un usuario guarda un memo con Markdown que evade el `sanitize` de marked 0.3.5 "
                   "(`server.js:126-128`): GHSA-vfvf-mqq8-rwqc (entidades HTML) o GHSA-7px7-7xjx-hxm8 (URI "
                   "`data:`). Todos los usuarios ven todos los memos (`app/data/memos-dao.js:28-30`) y Swig, "
                   "con `autoescape: false` (`server.js:135-142`), imprime la salida de `marked` tal cual "
                   "(`app/views/memos.html:31`): el script corre con la sesión de quien abre `/memos`, "
                   "cualquier usuario autenticado.",
         impacto="Alto", prob="Media", respuesta="Mitigar",
         mitigacion="Activar `autoescape` en Swig y marcar con `safe` solo la salida de `marked`; actualizar "
                    "`marked` dentro de semver, a 0.3.19 (H8). Ninguna de las dos se hace en este proyecto: "
                    "quedan como excepción documentada y se prueban en el pentest.",
         estado="Open", asvs=["V5.3.3", "V14.2.1"], control="revisión manual / pentest + SCA",
         hallazgo="H8 (parcial)", traza="línea base",
         verifica="Revisión manual / pentest (V5.3.3); `sca` para `marked@0.3.5` (V14.2.1)",
         nota="`marked` sigue en 0.3.5 y `autoescape: false` (`server.js:137`) sigue"),
    dict(id="AM-07", elem="F03", stride="Tampering",
         titulo="CSRF: acciones autenticadas desde otro sitio",
         escenario="Una página del atacante envía un formulario oculto a `POST /profile`, `/contributions`, "
                   "`/memos` o `/benefits` mientras la víctima tiene sesión y cambia, por ejemplo, la cuenta "
                   "bancaria de su perfil. No hay token anti-CSRF: `csurf` está comentado (`server.js:7`, "
                   "`server.js:104-113`), los formularios llevan `_csrf` vacío (`app/views/profile.html:73`) "
                   "y la cookie no define `SameSite` (`server.js:78-102`).",
         impacto="Medio", prob="Media", respuesta="Mitigar",
         mitigacion="Activar `csurf` y enviar el token en cada formulario. En este proyecto solo se añade "
                    "`SameSite=Lax` a la cookie (G8, H5), que impide enviarla en los POST entre sitios; el "
                    "token anti-CSRF queda como excepción documentada y se prueba en el pentest.",
         estado="Open", asvs=["V4.2.2", "V3.4.3"], control="revisión manual / pentest + DAST",
         hallazgo="H5 (parcial)", traza="línea base",
         verifica="Revisión manual / pentest para el token anti-CSRF (V4.2.2): la regla 10202 de ZAP no lo "
                  "detecta porque los formularios llevan un campo `_csrf`, aunque vacío "
                  "(`app/views/profile.html:73`); `dast`: ZAP baseline, cookie sin SameSite (regla 10054; "
                  "esperado) (V3.4.3)",
         nota="G8 añade `SameSite=Lax`; el token anti-CSRF sigue ausente"),
    dict(id="AM-08", elem="F03", stride="Tampering",
         titulo="Faltan cabeceras de seguridad (clickjacking, nosniff, X-Powered-By)",
         escenario="Un sitio del atacante incrusta `/login` o `/profile` en un iframe transparente y engaña "
                   "al usuario para que haga clic en la app (clickjacking). Las respuestas no traen "
                   "`X-Frame-Options` ni CSP (`helmet.frameguard()` está comentado, `server.js:44-45`) ni "
                   "`X-Content-Type-Options` (`server.js:63-64`), y delatan el framework con "
                   "`X-Powered-By: Express` (`server.js:42`; observado en `GET /login`). Va en T porque el "
                   "daño principal es el clickjacking, que hace que la víctima ejecute acciones que no "
                   "pretende; `X-Powered-By` es divulgación (I) menor y se agrupa aquí porque se corrige con "
                   "el mismo cambio de cabeceras.",
         impacto="Medio", prob="Media", respuesta="Mitigar",
         mitigacion="`app.disable(\"x-powered-by\")` y un middleware con `X-Frame-Options: DENY` y "
                    "`X-Content-Type-Options: nosniff` (G8, H5), sin `helmet`: la versión instalada, 2.3.0 "
                    "(`package-lock.json:19317`), depende de `helmet-csp` 1.2.2 (`package-lock.json:19336`), "
                    "afectado por GHSA-c3m8-x3cg-qm2c. La CSP queda en WARN porque las vistas tienen scripts "
                    "inline.",
         estado="Open", asvs=["V14.4.7", "V14.4.4", "V14.3.3"], control="DAST",
         hallazgo="H5", traza="corregida en G8",
         verifica="`dast`: ZAP baseline, reglas 10020, 10021 y 10037 (esperado; pasan a FAIL en G8)",
         nota="La CSP queda en WARN"),
    # ------------------------------------------------------------ R · Repudio
    dict(id="AM-09", elem="BIZ", stride="Repudiation",
         titulo="Sin auditoría de logins ni de cambios de perfil",
         escenario="Con una contraseña robada, alguien cambia la cuenta bancaria o el SSN de un empleado y "
                   "después nadie puede demostrar quién fue. La app no registra los logins correctos ni las "
                   "contraseñas inválidas (`app/routes/session.js:90-98`, `app/routes/session.js:116`); un "
                   "cambio de perfil solo deja «Updated user profile», sin usuario ni valores "
                   "(`app/data/profile-dao.js:85`), y uno de beneficios, «Updated benefits» "
                   "(`app/data/benefits-dao.js:33`).",
         impacto="Medio", prob="Media", respuesta="Mitigar",
         mitigacion="Registrar en un log estructurado cada login (correcto y fallido), logout y cambio de "
                    "perfil o de beneficios, con usuario, IP, hora y acción, sin credenciales, y enviarlo a "
                    "un destino que el servicio web no pueda borrar.",
         estado="Open", asvs=["V7.1.3"], control="revisión manual / pentest",
         hallazgo="", traza="pentest",
         verifica="Revisión manual / pentest (comparar el log tras un login y un cambio de perfil)"),
    dict(id="AM-10", elem="SES", stride="Repudiation",
         titulo="Log injection con el nombre de usuario",
         escenario="Un atacante envía `POST /login` con `userName=x%0d%0a` seguido de una línea falsa y "
                   "fabrica entradas en el log para ocultar su rastro o culpar a otro usuario. La app escribe "
                   "el valor sin codificar con `console.log(\"Error: attempt to login with invalid user: \", "
                   "userName)` (`app/routes/session.js:64`); el arreglo, que reemplaza los saltos de línea, "
                   "está comentado (`app/routes/session.js:66-80`).",
         impacto="Bajo", prob="Alta", respuesta="Mitigar",
         mitigacion="Reemplazar o codificar `\\r` y `\\n` antes de registrar el dato, como indica el código "
                    "comentado, y usar un logger estructurado que escape los valores.",
         estado="Open", asvs=["V7.3.1"], control="revisión manual / pentest",
         hallazgo="", traza="pentest",
         verifica="Revisión manual / pentest (`userName` con saltos de línea)"),
    # ------------------------------------------------------------ I · Divulgación de información
    dict(id="AM-11", elem="BIZ", stride="Information disclosure",
         titulo="IDOR en allocations: se lee la de otro usuario",
         escenario="Un usuario autenticado cambia el número de la URL, de `/allocations/2` a "
                   "`/allocations/3`, y ve las allocations de otro empleado. El handler toma el `userId` de "
                   "la URL y no de la sesión (`app/routes/allocations.js:16-18`; el arreglo con "
                   "`req.session` está comentado en `app/routes/allocations.js:12-15`) y el DAO consulta con "
                   "ese valor (`app/data/allocations-dao.js:81-83`).",
         impacto="Medio", prob="Alta", respuesta="Mitigar",
         mitigacion="Tomar `userId` de `req.session`, como indica el código comentado, e ignorar el de la "
                    "URL. No se corrige en este proyecto: queda como excepción documentada y como caso del "
                    "pentest.",
         estado="Open", asvs=["V4.2.1"], control="revisión manual / pentest",
         hallazgo="", traza="línea base",
         verifica="Revisión manual / pentest (cambiar el `userId` de la URL)"),
    dict(id="AM-12", elem="F01", stride="Information disclosure",
         titulo="Enumeración de usuarios por los mensajes de error",
         escenario="Un atacante prueba nombres en `POST /login`: la app responde «Invalid username» si no "
                   "existe e «Invalid password» si existe (`app/routes/session.js:60-61`, usados en "
                   "`app/routes/session.js:85` y `app/routes/session.js:94`) y así descubre cuentas válidas "
                   "para la fuerza bruta de AM-02. El registro también avisa «User name already in use» "
                   "(`app/routes/session.js:213`) y los errores no controlados muestran su mensaje al cliente "
                   "(`app/views/error-template.html:11`).",
         impacto="Bajo", prob="Alta", respuesta="Mitigar",
         mitigacion="Responder siempre con el mensaje genérico «Invalid username and/or password» "
                    "(`app/routes/session.js:59`; el arreglo está comentado en `app/routes/session.js:86-87` "
                    "y `app/routes/session.js:95-96`) y mostrar un error genérico con un identificador en "
                    "lugar del mensaje interno.",
         estado="Open", asvs=["V7.4.1"], control="revisión manual / pentest",
         hallazgo="", traza="pentest",
         verifica="Revisión manual / pentest (comparar las respuestas del login)"),
    dict(id="AM-13", elem="DB", stride="Information disclosure",
         titulo="Contraseñas y datos personales y financieros en claro en MongoDB",
         escenario="Quien lea la base (por un respaldo, otra vulnerabilidad o un acceso a la red de compose, "
                   "donde Mongo no pide credenciales: `docker-compose.yml:8`) obtiene las contraseñas tal "
                   "como se escribieron (`app/data/user-dao.js:25`, comparadas con `===` en "
                   "`app/data/user-dao.js:61`) y el SSN, la fecha de nacimiento, la dirección y las cuentas "
                   "bancarias sin cifrar (`app/data/profile-dao.js:53-65`). El hash y el cifrado existen, "
                   "pero comentados (`app/data/user-dao.js:26-30`, `app/data/profile-dao.js:15-40`).",
         impacto="Alto", prob="Media", respuesta="Mitigar",
         mitigacion="Guardar las contraseñas con una función de hash de contraseña mantenida (`bcrypt` o "
                    "argon2). No sirve el paquete declarado, `bcrypt-nodejs@0.0.3` (`package.json:8`): está "
                    "abandonado y, aunque se importa (`app/data/user-dao.js:1`), solo se llama desde código "
                    "comentado (`app/data/user-dao.js:26-30`). Cifrar "
                    "`ssn`, `dob` y las cuentas con una llave fuera del repositorio. No se corrige en este proyecto: queda como excepción documentada (app de "
                    "entrenamiento sin datos reales) y como caso del pentest.",
         estado="Open", asvs=["V2.4.1", "V6.1.1"], control="revisión manual / pentest",
         hallazgo="", traza="línea base",
         verifica="Revisión manual / pentest (leer `users` en la base)"),
    dict(id="AM-14", elem="F13", stride="Information disclosure",
         titulo="SSRF en el research proxy",
         escenario="Un usuario autenticado abre `/research?url=http://mongo:27017/&symbol=x` (o un host de la "
                   "red interna) y el servidor hace la petición y devuelve el cuerpo sin filtrar "
                   "(`app/routes/research.js:15-27`). La URL base viaja en un campo oculto que controla el "
                   "cliente (`app/views/research.html:17`) y no hay lista de destinos. Con una URL propia, el "
                   "HTML del atacante se sirve como `text/html` desde el origen de la app.",
         impacto="Alto", prob="Alta", respuesta="Mitigar",
         mitigacion="Fijar el destino en el servidor (la URL base no debe venir del cliente), validarlo "
                    "contra una lista de permitidos como `finance.yahoo.com`, bloquear IP privadas y de "
                    "loopback y no reenviar el cuerpo como HTML. No se corrige en este proyecto: queda como "
                    "excepción documentada y como caso del pentest.",
         estado="Open", asvs=["V12.6.1"], control="SAST + pentest",
         hallazgo="", traza="línea base",
         verifica="`sast`: regla propia `nodegoat-ssrf-request-url` (esperado; queda en la línea base) y "
                  "pentest"),
    dict(id="AM-15", elem="SES", stride="Information disclosure",
         titulo="Secretos embebidos en el repositorio y en la imagen",
         escenario="Cualquiera que lea el repositorio público obtiene `cookieSecret` y `cryptoKey` "
                   "(`config/env/all.js:8-9`), la clave de la API de ZAP (`config/env/development.js:6`, "
                   "`config/env/test.js:6`) y la llave privada RSA (`artifacts/cert/server.key:1`). El "
                   "`Dockerfile` la copia a la imagen (`Dockerfile:13`) porque `.dockerignore` no la excluye "
                   "(`.dockerignore:1-6`). Leerlos lo puede hacer cualquiera, pero aprovecharlos necesita otra "
                   "condición: `cookieSecret` firma las cookies de sesión (`server.js:82`), pero hace falta "
                   "conocer el ID de una sesión válida; `cryptoKey` solo la usa el cifrado comentado "
                   "(`app/data/profile-dao.js:15-40`) y la llave es de un HTTPS que también está comentado "
                   "(`server.js:18-28`).",
         impacto="Medio", prob="Media", respuesta="Mitigar",
         mitigacion="Leer `COOKIE_SECRET` y `CRYPTO_KEY` del entorno, con un valor aleatorio por proceso si "
                    "faltan; quitar `zapApiKey` del código y borrar `artifacts/cert/` (G6, H3); mantener el "
                    "gate `secretos`. La llave sigue en el historial de git: es un certificado autofirmado "
                    "vencido en 2016 y sin uso.",
         estado="Open", asvs=["V2.10.4"], control="secretos + SAST",
         hallazgo="H3", traza="corregida en G6",
         verifica="`secretos` (Gitleaks) y `sast` (Semgrep, secreto embebido de express-session): esperado"),
    dict(id="AM-16", elem="SES", stride="Information disclosure",
         titulo="Credenciales y secretos escritos en el log al arrancar",
         escenario="Quien tenga acceso a los logs del contenedor (`docker logs`, el log del CI) ve "
                   "credenciales y secretos: `artifacts/db-reset.js:98-99` imprime cada usuario semilla con "
                   "su contraseña en cada arranque (`docker-compose.yml:9`) y `config/config.js:12-13` "
                   "imprime toda la configuración, incluidos `cookieSecret` y `cryptoKey` "
                   "(`config/env/all.js:8-9`).",
         impacto="Medio", prob="Baja", respuesta="Mitigar",
         mitigacion="No imprimir contraseñas ni la configuración: registrar solo los nombres de usuario "
                    "sembrados y las claves de configuración, sin sus valores. G6 mueve los secretos al "
                    "entorno pero no cambia estos `console.log`.",
         estado="Open", asvs=["V7.1.1"], control="revisión manual",
         hallazgo="", traza="pentest",
         verifica="Revisión manual (`docker compose logs` tras el arranque)"),
    dict(id="AM-17", elem="F01", stride="Information disclosure",
         titulo="Credenciales y cookie de sesión viajan sin cifrar (HTTP)",
         escenario="Un atacante en la misma red (Wi-Fi, un intermediario) captura el tráfico HTTP, lee "
                   "`userName` y `password` del login y roba la cookie `connect.sid`, que no lleva `Secure`; "
                   "también ve el SSN y los datos bancarios del perfil. El servidor solo escucha en HTTP "
                   "(`server.js:144-147`), la variante HTTPS está comentada (`server.js:149-155`) y compose "
                   "publica el 4000 sin TLS (`docker-compose.yml:10-11`).",
         impacto="Alto", prob="Media", respuesta="Mitigar",
         mitigacion="Servir por HTTPS (Express con certificado válido o un proxy inverso), marcar la cookie "
                    "`Secure` y enviar HSTS. Es una excepción de diseño: el enunciado prohíbe exponer la "
                    "app, que solo corre en local; no se corrige en este proyecto.",
         estado="Open", asvs=["V9.1.1"], control="revisión manual",
         hallazgo="", traza="línea base",
         verifica="Revisión manual de diseño (ZAP baseline corre sobre HTTP en localhost, así que no lo mide)"),
    # ------------------------------------------------------------ D · Denegación de servicio
    dict(id="AM-18", elem="BIZ", stride="Denial of service",
         titulo="Un solo request detiene la app: while(true) por eval o $where",
         escenario="Node atiende todo en un solo hilo. Un usuario autenticado envía `preTax=while(true){}` "
                   "a `POST /contributions` y el `eval` (`app/routes/contributions.js:32`) bloquea el event "
                   "loop para todos; con `threshold=0';while(true){}'` en `GET /allocations/2`, el `$where` "
                   "(`app/data/allocations-dao.js:78`) deja la consulta colgada y a MongoDB ocupado. Con "
                   "`process.exit(1)`, el `until` de compose reinicia la app y vuelve a ejecutar "
                   "`db-reset.js`, que borra y resiembra la base (`docker-compose.yml:9`; "
                   "`artifacts/db-reset.js:79-81`).",
         impacto="Alto", prob="Alta", respuesta="Mitigar",
         mitigacion="Eliminar las dos vías de ejecución de código: `toPercent()` en G5 (H2) y "
                    "`toThreshold()` con `$gt` (H6). El proyecto corrige la primera, con pruebas de "
                    "propiedades en el pipeline; la del `$where` no se corrige. Las reglas propias "
                    "`nodegoat-eval-request` y `nodegoat-mongo-where-interpolation` siguen como control.",
         estado="Open", asvs=["V5.2.4", "V5.3.4"], control="SAST",
         hallazgo="H2, H6", traza="corregida en G5",
         verifica="`sast`: `nodegoat-eval-request` y `nodegoat-mongo-where-interpolation` (esperado) y "
                  "pruebas de propiedades de `toPercent()`",
         nota="Solo la vía del `eval` (H2); la del `$where` (H6) sigue abierta, en la línea base"),
    # ------------------------------------------------------------ E · Elevación de privilegios
    dict(id="AM-19", elem="BIZ", stride="Elevation of privilege",
         titulo="/benefits sin comprobar el rol de administrador",
         escenario="Un empleado sin privilegios abre `/benefits` o envía `POST /benefits` con `userId` y "
                   "`benefitStartDate`: las rutas solo exigen `isLoggedIn` (`app/routes/index.js:55-56`). "
                   "`isAdmin` existe (`app/routes/session.js:25-34`) pero ninguna ruta lo usa (el arreglo "
                   "está comentado en `app/routes/index.js:57-60`) y solo se oculta el menú "
                   "(`app/views/layout.html:48-50`). Así ve a los empleados (`app/data/benefits-dao.js:16-20`) "
                   "y cambia sus fechas de beneficio (`app/data/benefits-dao.js:23-30`): lee y modifica "
                   "datos de todos los usuarios, no solo los propios.",
         impacto="Alto", prob="Alta", respuesta="Mitigar",
         mitigacion="Encadenar `isAdmin` después de `isLoggedIn` en las dos rutas, como indica el código "
                    "comentado. No se corrige en este proyecto: queda como excepción documentada y como caso "
                    "del pentest.",
         estado="Open", asvs=["V4.1.3"], control="revisión manual / pentest",
         hallazgo="", traza="línea base",
         verifica="Revisión manual / pentest (abrir `/benefits` con `user1`)"),
    dict(id="AM-20", elem="SES", stride="Elevation of privilege",
         titulo="Contenedor con base sin soporte y npm/yarn en runtime",
         escenario="Si un atacante ejecuta código en el contenedor (por ejemplo con el `eval` de AM-04), la "
                   "imagen `node:12-alpine` (Node 12 sin soporte desde 2022, sin digest: `Dockerfile:1`, "
                   "`Dockerfile:7`) no recibe parches y trae `npm` y `yarn` para instalar herramientas. "
                   "`COPY` copia todo el contexto, incluida la llave privada (`Dockerfile:13`), y no hay "
                   "`HEALTHCHECK`. El `USER node` (`Dockerfile:17`) limita el daño. La amenaza es del "
                   "contenedor web, pero en Threat Dragon una caja de límite no admite amenazas: se cuelga de "
                   "SES, uno de los procesos que corren en él.",
         impacto="Medio", prob="Media", respuesta="Mitigar",
         mitigacion="`node:22-alpine` fijada por digest, `npm ci --omit=dev --ignore-scripts`, sin `npm`, "
                    "`npx` ni `yarn` en runtime, código de solo lectura, `HEALTHCHECK`, `cap_drop: ALL` y "
                    "`no-new-privileges` en compose (G4, H1).",
         estado="Open", asvs=["V14.2.1"], control="IaC",
         hallazgo="H1", traza="corregida en G4",
         verifica="`iac`: Checkov sobre `infra/Dockerfile` (p. ej. CKV_DOCKER_2, sin HEALTHCHECK; esperado) "
                  "y Trivy sobre la imagen",
         nota="Si Node 22 rompe el driver de MongoDB, el respaldo documentado conserva `node:12` con la excepción «runtime EOL»"),
    dict(id="AM-21", elem="SWG", stride="Elevation of privilege",
         titulo="Dependencias de runtime con vulnerabilidades críticas conocidas",
         escenario="`npm audit` sobre `package-lock.json` (2026-12-02) da 52 vulnerabilidades de runtime, 17 "
                   "críticas y 25 altas. De las críticas, la de camino más directo desde HTTP es `bson` 1.0.9 "
                   "(`package-lock.json:16078`), que trae el driver `mongodb` (`package.json:18`). Su aviso "
                   "(GHSA-v8w9-2789-6hhr, CVE-2020-7610, CWE-502) dice que las versiones anteriores a 1.1.4 "
                   "ignoran un `_bsontype` desconocido y serializan el objeto como documento y no como el tipo "
                   "BSON previsto; el body parser JSON (`server.js:71`) deja que cualquier cliente envíe esos "
                   "objetos. Va en E por el peor caso que declara el aviso (CVSS 9.8: por red, sin privilegios "
                   "y con impacto alto en confidencialidad, integridad y disponibilidad), es decir, que un "
                   "cliente sin privilegios lea o cambie datos que la app no le concede. El aviso no documenta "
                   "una escalada concreta: el impacto Alto es ese peor caso, no algo demostrado. `marked` se "
                   "trata en AM-06. `forever` (`package.json:15`) arrastra una cadena crítica (minimist, "
                   "nconf) pero solo lo usa `Procfile:1`: no es alcanzable por HTTP.",
         impacto="Alto", prob="Media", respuesta="Mitigar",
         mitigacion="Quitar `forever` y cambiar el `Procfile` a `node server.js` (G7, H4); actualizar dentro "
                    "de semver las dependencias de runtime con `npm audit fix --omit=dev` (H8, que este proyecto "
                    "no hace; `marked` se detalla en AM-06). `swig` no tiene corrección y se declara `not_affected` en el VEX; "
                    "`bson` y `mongodb@2` quedan como excepción documentada, con plan de migrar el driver.",
         estado="Open", asvs=["V14.2.1"], control="SCA",
         hallazgo="H4, H8", traza="corregida en G7",
         verifica="`sca`: gate de Grype (`--fail-on critical --only-fixed`) sobre el SBOM de las dependencias "
                  "npm, y Dependabot (PR semanales de npm); `iac`: el reporte completo de Trivy sobre la imagen "
                  "también lista las librerías npm, pero su gate solo cubre paquetes del SO (`--pkg-types os`)",
         nota="Solo `forever` (H4). Residual en la línea base: las dependencias de H8, `swig` (VEX) y "
              "`bson`/`mongodb@2` (plan: migrar el driver)"),
]

# Comprobaciones locales: si algo no cuadra, falla al importar en vez de escribir un modelo roto.
_STRIDE = {"Spoofing", "Tampering", "Repudiation", "Information disclosure", "Denial of service",
           "Elevation of privilege"}
assert len({a["id"] for a in AMENAZAS}) == len(AMENAZAS), "ids de amenaza repetidos"
assert {a["stride"] for a in AMENAZAS} == _STRIDE, "tiene que haber al menos una amenaza por categoría STRIDE"
for _a in AMENAZAS:
    assert _a["estado"] in ("Open", "Mitigated", "NotApplicable"), _a["id"]
    assert _a["respuesta"] in ("Mitigar", "Aceptar", "Transferir", "Eliminar"), _a["id"]
    assert _a["asvs"] and _a["control"] and _a["verifica"], f'{_a["id"]}: falta asvs, control o verifica'
    assert _a["traza"] in ("pentest", "línea base") or _a["traza"].startswith("corregida en G"), _a["id"]
