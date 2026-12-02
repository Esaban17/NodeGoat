## Lecciones aprendidas

- **Un gate que no se prueba en negativo no es un gate.** La comprobación del escaneo autenticado de ZAP pasaba aunque la contraseña fuera incorrecta: el spider se registraba solo por `/signup`, obtenía una sesión propia y llegaba a `/profile`. Se detectó al repetir la prueba con una contraseña mala. Ahora el plan excluye `/signup` y exige estadísticas de autenticación de ZAP; con una contraseña incorrecta el job termina con error.
- **Bloquear solo lo nuevo permite empezar.** Con 14 vulnerabilidades críticas, 3 secretos y 15 reglas de ZAP disparando, exigir cero hallazgos habría dejado el pipeline en rojo permanente. La línea base con justificación por entrada dejó `main` en verde y cada corrección quitó su propia excepción.
- **Quitar lo que no se usa rinde más que parchar.** Eliminar `forever`, que nada invocaba, bajó las vulnerabilidades críticas de 14 a 4 y el SBOM de 418 a 129 componentes.
- **Las herramientas tienen puntos ciegos que hay que medir.** El gate de licencias pasaba sin evaluar dependencias de terceros, porque el lockfile no declara sus licencias; se documentó como limitación. Y las reglas pasivas de ZAP cambian entre la máquina local y el runner, porque allí ZAP actualiza sus complementos al arrancar.
- **Un fallo de infraestructura no debe parecer un hallazgo, ni al revés.** En un run el registro no sirvió la imagen de ZAP y en otro Grype no pudo descargar su base de datos; en ambos casos el gate falló cerrado. La descarga de ZAP pasó a un paso propio para distinguirlo.
- **Defensa en profundidad real.** En el pull request de evidencia, el `USER root` del Dockerfile lo bloqueó SAST antes de que se construyera la imagen; Checkov también lo marca en local.
- **La evidencia también se versiona con cuidado.** Los reportes del estado inicial quedaron fuera del repositorio por un patrón de `.gitignore` sin anclar, y uno de ellos traía un fragmento de la llave de demo. Se corrigió el patrón y se redactó el fragmento.

## Próximos pasos

1. Corregir los hallazgos abiertos: inyección `$where` en `allocations`, redirección abierta en `/learn` y actualización de dependencias dentro de semver (`marked`, `qs`, `underscore`, `proxy-addr`); migrar el driver de MongoDB para salir de `bson` 1.0.9.
2. Definir una Content-Security-Policy (hoy las vistas usan scripts en línea) y fijar `NODE_ENV=production` en el compose.
3. Generar el SBOM con las dependencias instaladas para que el gate de licencias evalúe las de terceros.
4. Quitar `apk` y el OpenSSL del sistema de la imagen final, y actualizar el digest de la base cuando publique las correcciones.
5. Publicar el SBOM y los hallazgos en Dependency-Track y DefectDojo desde el pipeline, con instancias alcanzables por el runner.
6. Ejecutar el plan de pentest y registrar sus hallazgos; definir plazos de corrección por severidad.
