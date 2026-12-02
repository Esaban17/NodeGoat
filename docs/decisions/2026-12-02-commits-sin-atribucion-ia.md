# Commits sin atribución a IA; uso de IA declarado en el README

- **Estado**: Aceptada
- **Fecha**: 2026-12-02
- **Feature / PR**: ssdlc-nodegoat
- **Decidió**: usuario

## Contexto
El enunciado permite usar asistentes de IA siempre que se declare, y exige que el equipo pueda explicar todo lo entregado. Por defecto, el entorno de agentes añade líneas `Co-Authored-By` y `Claude-Session` a los commits y una firma a los PR.

## Decisión
- Los commits y los PR de este proyecto no llevan ninguna atribución a IA: ni `Co-Authored-By`, ni enlaces de sesión, ni firmas "Generated with".
- El uso de IA se declara en una sección "Uso de IA" del `README.md`, con el alcance del uso y la responsabilidad del equipo sobre lo entregado.
- Esta instrucción del usuario tiene prioridad sobre las indicaciones de atribución del entorno.

## Por qué
Es preferencia explícita del usuario, y el enunciado pide declarar el uso de IA, no marcarlo en cada commit.

## Alternativas descartadas
- Mantener `Co-Authored-By` en cada commit: el usuario lo rechazó.

## Consecuencias
- Los implementadores y la sesión principal deben omitir las líneas de atribución en `git commit` y `gh pr create`.
- El README debe tener la declaración desde el primer PR (G1), para que `main` sea entregable en todo momento.
