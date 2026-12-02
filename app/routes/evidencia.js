// EVIDENCIA (este PR no se mergea): hallazgo introducido a propósito para demostrar que el gate de SAST bloquea.
// Evalúa como código un parámetro de la petición: inyección de JavaScript del lado del servidor.
function EvidenciaHandler() {
    "use strict";

    this.calcular = (req, res) => {
        const resultado = eval(req.query.x);
        return res.send(String(resultado));
    };
}

module.exports = EvidenciaHandler;
