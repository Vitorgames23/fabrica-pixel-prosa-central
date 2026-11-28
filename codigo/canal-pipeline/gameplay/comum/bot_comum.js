/* Pixel Prosa — laço comum dos bots (21/11/2026). Cada jogo dá um objeto com:
 *   ready() -> bool, init(), score() -> int, over() -> bool, step(nivel), restart(), stepMs(nivel) opcional
 * e o laço manda os eventos REAIS para o gravar.py (POST /evento): ready/start/score/crash/restart.
 * Níveis por tentativa (o bot "treina"): 1-2 APRENDIZ, 3-4 MELHORANDO, 5-6 LIGADA, 7+ FOCADA. */
window.PP = (function () {
  var t0 = performance.now();
  function now() { return (performance.now() - t0) / 1000; }
  function log(o) {
    o.t = +now().toFixed(3);
    try {
      fetch("/evento", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(o) }).catch(function () {});
    } catch (e) {}
  }
  function set(id, v) { var n = document.getElementById(id); if (n) n.textContent = v; }
  var LV = [{ name: "APRENDIZ", max: 2 }, { name: "MELHORANDO", max: 4 }, { name: "LIGADA", max: 6 }, { name: "FOCADA", max: 1e9 }];
  function levelOf(a) { for (var i = 0; i < LV.length; i++) if (a <= LV[i].max) return LV[i].name; return "FOCADA"; }
  function run(game, opts) {
    opts = opts || {};
    var attempt = 0, high = 0, lastSent = -1, waiting = false, lastStep = 0, readyLogged = false;
    var every = opts.scoreEvery || 50, pad = opts.pad || 5;
    function tick() {
      try {
        if (!attempt) {
          if (game.ready()) {
            if (!readyLogged) { readyLogged = true; log({ event: "ready" }); }
            attempt = 1;
            game.init && game.init();
            log({ event: "start", attempt: attempt, level: levelOf(attempt) });
          }
          return;
        }
        var lv = levelOf(attempt);
        var sc = game.score() | 0;
        if (sc > high) high = sc;
        set("st-pontos", String(sc).padStart(pad, "0")); set("st-tentativa", attempt); set("st-recorde", high); set("st-nivel", lv);
        if (waiting) return;
        if (game.over()) {
          waiting = true;
          log({ event: "crash", attempt: attempt, score: sc, high: high, level: lv });
          setTimeout(function () {
            attempt += 1; lastSent = -1;
            log({ event: "restart", attempt: attempt, level: levelOf(attempt), high: high });
            try { game.restart(); } catch (e) { console.warn(e); }
            setTimeout(function () { waiting = false; }, opts.afterRestartMs || 600);
          }, opts.restartMs || 1500);
          return;
        }
        if (sc !== lastSent && (sc - lastSent >= every || (sc % every === 0 && sc > lastSent))) {
          lastSent = sc;
          log({ event: "score", attempt: attempt, score: sc, high: high, level: lv });
        }
        var n = performance.now();
        if (n - lastStep >= (game.stepMs ? game.stepMs(lv) : 0)) { lastStep = n; game.step(lv); }
      } catch (e) { console.warn(e); }
    }
    setInterval(tick, opts.tickMs || 16);
  }
  return { log: log, run: run, levelOf: levelOf, now: now };
})();
