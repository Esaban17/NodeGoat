# Mapa de features (flujos E2E)

Flujos de usuario que la verificación E2E (Playwright) recorre en cada grupo. FM-01 se corre siempre, como humo.

- **Base de las URLs:** `http://localhost:${HOST_PORT}` (4100 en la verificación local; nunca 4000, que es `nodegoat-base`).
- **Levantar desde el branch:**

  ```bash
  COMPOSE_PROJECT_NAME=nodegoat-<grupo> HOST_PORT=4100 EXTRA_CA_BUNDLE=…/.local/ca-bundle.pem \
    docker compose -f infra/docker-compose.yml up -d --build --wait
  ```

- **Cuenta:** `user1` / `User1_123` (cuenta semilla pública de la app de entrenamiento; `admin` / `Admin_123` para `/benefits`).

| ID | Flujo | Pasos y selectores | Resultado esperado | Grupos |
|---|---|---|---|---|
| FM-01 | Login | `/login`; `#userName`=`user1`, `#password`=`User1_123`; clic en `#loginform button[type=submit]` | la URL termina en `/dashboard`; existe `#logout-menu-link` | todos (humo) |
| FM-02 | Login inválido | `/login`; `#userName`=`user1`, `#password`=`x`; enviar | sigue en `/login` y se ve el texto de error ("Invalid password") | G4 |
| FM-03 | Contribuciones válidas | después de FM-01: `#contributions-menu-link`; `input[name=preTax]`=`10`, `input[name=roth]`=`5`, `input[name=afterTax]`=`5`; enviar `form[action="/contributions"] button[type=submit]` | mensaje de éxito y valores guardados | G5 |
| FM-04 | Contribución maliciosa | igual que FM-03, con `preTax`=`process.exit(1)` | "Invalid contribution percentages"; la app sigue respondiendo (FM-01 vuelve a pasar) | G5 |
| FM-05 | Allocations con umbral | después de FM-01: `#allocations-menu-link`; `input[name=threshold]`=`10`; enviar | se ve la tabla. Con `threshold`=`0';while(true){}'` la respuesta llega en menos de 5 s, muestra la página de error y la app sigue viva (**pendiente:** G10 no se implementó; hoy la consulta no termina, así que este caso no se prueba) | G10 (no implementado) |
| FM-06 | Learning resources | después de FM-01: `GET /learn?url=https://www.khanacademy.org/economics-finance-domain/core-finance/investment-vehicles-tutorial/ira-401ks/v/traditional-iras` (`#learn-menu-link`, `app/views/layout.html:62`) | 302 a esa URL. En cambio, `GET /learn?url=https://evil.example/` da 302 a `/dashboard` (**pendiente:** G11 no se implementó; hoy redirige a la URL enviada) | G11 |
| FM-07 | Cabeceras de seguridad | `GET /login` | sin `X-Powered-By`; con `X-Content-Type-Options: nosniff` y `X-Frame-Options: DENY`; `Set-Cookie` con `SameSite=Lax` y `HttpOnly` | G8 |
| FM-08 | Memos | después de FM-01: `#memos-menu-link`; `textarea[name=memo]`=`**hola**`; enviar | el memo se muestra con negrita (marked sigue funcionando) | G12 (no implementado; el flujo vale con `marked` 0.3.5) |
| FM-09 | Logout | `#logout-menu-link` | `/logout` responde 302 a `/`, que a su vez redirige a `/login` (el navegador termina en `/login`); después, `/dashboard` redirige a `/login` | G4 |
