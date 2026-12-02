// Fixtures de `semgrep --test .semgrep/` para las reglas de nodegoat.yml.
// `ruleid:` marca la línea que la regla debe reportar; `ok:` la que no debe reportar.
/* eslint-disable */
const http = require("http");
const needle = require("needle");

function contributions(req, res) {
    // ruleid: nodegoat-eval-request
    const preTax = eval(req.body.preTax);
    const raw = req.query.code;
    // ruleid: nodegoat-eval-request
    const fn = new Function("x", raw);
    // ruleid: nodegoat-eval-request
    setTimeout(req.query.cb, 10);
    // ok: nodegoat-eval-request
    const afterTax = parseInt(req.body.afterTax, 10);
    // ok: nodegoat-eval-request
    eval("1 + 1");
    // ok: nodegoat-eval-request
    setTimeout(() => res.end(), 10);
}

function allocations(parsedUserId, threshold) {
    return {
        // ruleid: nodegoat-mongo-where-interpolation
        $where: `this.userId == ${parsedUserId} && this.stocks > '${threshold}'`
    };
}

function allocationsSafe(parsedUserId, n) {
    // ok: nodegoat-mongo-where-interpolation
    const a = { $where: "this.stocks > 10" };
    // ok: nodegoat-mongo-where-interpolation
    return { userId: parsedUserId, stocks: { $gt: n } };
}

function learn(req, res) {
    // ruleid: nodegoat-open-redirect-request
    res.redirect(req.query.url);
    // ruleid: nodegoat-open-redirect-request
    res.redirect(302, "https://x.example/" + req.params.path);
    // ok: nodegoat-open-redirect-request
    res.redirect("/dashboard");
}

function research(req, res) {
    const url = req.query.url + req.query.symbol;
    // ruleid: nodegoat-ssrf-request-url
    needle.get(url, () => res.end());
    // ruleid: nodegoat-ssrf-request-url
    http.get(req.body.target, () => res.end());
    // ok: nodegoat-ssrf-request-url
    needle.get("https://api.example.com/quote?symbol=" + encodeURIComponent("GOOG"), () => res.end());
}
