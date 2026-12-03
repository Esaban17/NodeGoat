<div class="portada">

Universidad Galileo · Ciberseguridad en el desarrollo

# Proyecto final: Desarrollo seguro de una aplicación

## OWASP NodeGoat llevado por todo el ciclo de desarrollo seguro

**Integrantes**

Estuardo Saban · carné 26004193

Luis André Morales · carné 20077954

**Repositorio:** <https://github.com/Esaban17/NodeGoat> (fork público de OWASP/NodeGoat)

2 de diciembre de 2026

</div>

# 1. Portada y resumen ejecutivo

**Qué se hizo.** Se tomó OWASP NodeGoat (Node.js, Express y MongoDB; vulnerable a propósito) y se llevó por el ciclo de desarrollo seguro completo: diagnóstico de madurez, diseño, modelo de amenazas, pipeline con guardrails, corrección de hallazgos y plan de pentest. Todo vive en el fork, en `security/`, `infra/` y `.github/workflows/devsecops.yml`.

**Resultados principales.**

- **Pipeline de 7 etapas en cada pull request hacia `main`:** secretos (Gitleaks), SAST (Semgrep, con 4 reglas propias y salida SARIF), SCA (SBOM CycloneDX con Syft, vulnerabilidades con Grype y licencias con Grant), build, IaC e imagen (Checkov y Trivy), DAST (ZAP baseline y escaneo autenticado) y publicación. Permisos mínimos, acciones fijadas por SHA e imágenes por digest, sin `continue-on-error`.
- **Gates reales.** Sobre el código original el pipeline quedó en rojo en secretos, SCA, IaC y DAST; quedó en verde solo con excepciones justificadas una a una. Dos pull requests de evidencia (#7 y #9), que no se mergean, muestran el bloqueo en vivo.
- **Diseño y amenazas.** Arquitectura, DFD de nivel 0 y 1 con 3 límites de confianza, clasificación de datos, 24 requisitos de OWASP ASVS 4.0.3 y 21 amenazas STRIDE (6 críticas), cada una trazada a un requisito y al control que la verifica.
- **5 hallazgos corregidos, cada uno con su pull request y su antes y después:** Dockerfile endurecido (#2), `eval` sobre la entrada del usuario (#3), secretos en el repositorio (#4), dependencia sin uso que arrastraba las vulnerabilidades críticas (#5) y cabeceras de seguridad con cookie SameSite (#6). Cada corrección retiró su propia excepción de la línea base.
- **Lo que queda abierto, documentado:** 3 hallazgos sin corregir (inyección `$where`, redirección abierta y dependencias desactualizadas), 4 excepciones de dependencias, 3 de la imagen base y un caso VEX. El plan de pentest prioriza 20 casos de OWASP WSTG según el modelo de amenazas.
- **Madurez (OWASP SAMM):** de 0.00 a 0.43 sobre 3 con lo que el repositorio hace solo, y 0.47 con la importación de los reportes en DefectDojo, que el equipo hizo el 2026-12-02. La mejora está en Secure Build (1.50) y Security Testing (1.00).

**Pendientes manuales del equipo.** La protección de rama, la publicación en Dependency-Track y DefectDojo (instancias locales) y las capturas de pantalla dependen de pasos que no se automatizan desde el repositorio. Se completaron el 2026-12-02 y sus capturas están en las secciones 4 a 7.

**Uso de IA.** Se usaron asistentes de IA para redactar y revisar código, configuración y documentación; el equipo verificó, ejecutó y puede explicar todo lo entregado (ver la sección «Uso de IA» del README).
