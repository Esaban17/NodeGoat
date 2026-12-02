# ZAP: toda regla que dispara hoy entra en WARN, aunque sea High

- **Estado**: Aceptada. Reemplaza el criterio de `.zap/rules.tsv` del spec ("FAIL: toda regla de riesgo High") y precisa la fila DAST de [gates-trinquete-con-linea-base](./2026-12-02-gates-trinquete-con-linea-base.md).
- **Fecha**: 2026-12-02
- **Feature / PR**: ssdlc-nodegoat · (PR G1)
- **Decidió**: usuario (propuesta por el equipo durante la implementación del pipeline; validada el 2026-12-02)

## Contexto
El spec ponía en FAIL toda regla High y las Medium que no disparan. En la calibración, la regla 10028 (Off-site Redirect, High) dispara hoy por `/learn?url=` (open redirect intencional, `app/routes/index.js:72`), que se corrige en G11. Si esa regla estuviera en FAIL, el gate DAST quedaría en rojo en `main` hasta G11, y eso es justo lo que el trinquete quiere evitar.

Además, `zap-baseline.py` actualiza sus complementos al arrancar en el runner. Por eso pueden aparecer reglas pasivas que no existían en la calibración local (10049, 10063, 10099, 10110 y 90004 aparecieron así en el run "antes").

## Decisión
- **WARN:** toda regla que dispara hoy, sin importar su riesgo (incluida 10028, High). Cada una lleva su justificación y su destino (grupo que la corrige o motivo de la excepción). La corrección la devuelve a FAIL.
- **FAIL:** toda regla que hoy no dispara, sea cual sea su riesgo.
- **IGNORE:** solo ruido sin relación con la app: 10027 (comentarios sospechosos) y 10116 (ZAP is Out of Date, que compara la versión fijada de ZAP con la última publicada). 10116 es la única excepción al criterio "no dispara → FAIL": todavía no ha disparado, pero se ignora de forma preventiva porque, en cuanto salga un ZAP nuevo, pondría el gate en rojo sin que la app haya cambiado.
- **Reglas nuevas:** las que ZAP incorpora al actualizar complementos en el runner entran como WARN por defecto: `zap-baseline.py` trata como WARN toda regla que no está en `rules.tsv`, y con `-I` un WARN no bloquea. Se clasifican con este mismo criterio en el siguiente PR que toque `rules.tsv`.

## Por qué
- Es el mismo trinquete que usan los demás gates: bloquea lo nuevo y deja la deuda visible con un destino.
- Poner en FAIL una regla que ya dispara deja el gate en rojo permanente, y un gate en rojo permanente se ignora.

## Alternativas descartadas
- **10028 en FAIL desde G1:** `main` quedaría en rojo hasta que se mergee G11.
- **Excluir `/learn` del escaneo:** se ocultaría el hallazgo en lugar de registrarlo.

## Consecuencias
- Mientras G11 no se mergee, un open redirect nuevo en otra ruta no bloquea en el DAST, porque la regla está en WARN. Sí lo bloquea el SAST: la regla propia `nodegoat-open-redirect-request` tiene severidad ERROR y el gate de Semgrep bloquea los hallazgos ERROR nuevos. `express-open-redirect` (WARNING) solo lo reporta.
- Las reglas que aparecen solo en algunos runs, porque el spider del baseline a veces entra con una sesión creada en `/signup` (10019, 10028, 90022), siguen en WARN aunque un run concreto no las muestre.
