# Evidencia de que los gates bloquean (este PR no se mergea)

Tres hallazgos introducidos a propósito sobre `main`:

| Cambio | Gate que debe bloquear |
|---|---|
| `app/routes/evidencia.js`: `eval(req.query.x)` | `sast` (Semgrep: `nodegoat-eval-request`, `code-string-concat`) |
| `evidencia/llave-desechable.pem`: llave RSA recién generada, que no se usa en ningún lado | `secretos` (Gitleaks: `private-key`) |
| `package.json`: `lodash@4.17.4` | `sca` (Grype: crítica con corrección fuera de la línea base) |
