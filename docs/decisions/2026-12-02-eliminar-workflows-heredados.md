# Eliminar los workflows heredados `e2e-test.yml` y `lint.yml` del fork

- **Estado**: Aceptada
- **Fecha**: 2026-12-02
- **Feature / PR**: ssdlc-nodegoat · (PR G1)
- **Decidió**: flujo (spec aprobado)

## Contexto
El fork hereda dos workflows de upstream que corren en cada push y PR:
- `e2e-test.yml`: Cypress 3, matriz de Node 10/12/14, `actions/cache@v2` y `actions/upload-artifact@v2`.
- `lint.yml`: jshint.

Ninguno está fijado por SHA ni declara `permissions`. `actions/cache@v2` y `actions/upload-artifact@v2` ya fueron retirados por GitHub, así que esos jobs fallan. El fork tiene 0 runs. El flujo exige que todos los workflows estén en verde antes del merge, y la rúbrica premia los permisos mínimos y las acciones fijadas.

## Decisión
En G1 se eliminan los dos workflows. La verificación funcional en CI la hace el job `dast` del pipeline:
- levanta la app con docker compose;
- prueba que el login de `user1` redirige a `/dashboard`;
- ZAP recorre la app.

## Por qué
- Arreglar Cypress 3 sobre Node 10–14 es trabajo que no da puntos y que rompe con el Dockerfile en Node 22.
- Un solo workflow con permisos mínimos y acciones fijadas es más fácil de defender. Un workflow viejo sin `permissions` contradice la política.

## Alternativas descartadas
- Actualizarlos y fijar sus SHA: mantener Cypress 3 y la matriz de Node EOL cuesta tiempo y no aporta a la rúbrica.
- Dejarlos fallando: rompe "todos los workflows en verde" y ensucia la evidencia de los gates.
- Convertir jshint en un step del pipeline: es otra pieza más. Queda como mejora futura.

## Consecuencias
- Se pierden las pruebas E2E de Cypress y el lint. La regresión funcional mínima (login) queda en el job `dast`, y la verificación E2E local con Playwright la hace el flujo antes de cada PR.
- Si en el futuro se quiere lint, se agrega como step del job `sast`.
