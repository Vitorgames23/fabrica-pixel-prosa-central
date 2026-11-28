/* Pixel Prosa — bot do javascript-breakout (21/11/2026). Mexe a raquete com moveLeft/moveRight
 * (mesma velocidade de quem joga no teclado). APRENDIZ: reage atrasado e mira torto; MELHORANDO: segue a bola;
 * LIGADA: prevê onde a bola cai (com quique nas paredes); FOCADA: prevê e mira pelo canto da raquete.
 * Pontos = placar do próprio jogo; uma tentativa = uma partida (3 vidas). */
(function () {
  function W() { var f = document.getElementById("game"); return f && f.contentWindow; }
  function G() { var w = W(); return w && w.Game && w.Game.current; }
  var alvo = null, ultimaLeitura = 0, erro = 0, ultimoDy = 0;
  function prever(g) {
    var b = g.ball, p = g.paddle, c = g.court;
    if (b.dy <= 0) return null;
    var yAlvo = p.y - b.radius, x = b.x, y = b.y, dx = b.dx, dy = b.dy;
    var t = (yAlvo - y) / dy;
    if (t < 0) return null;
    x = x + dx * t;
    var L = c.left + b.radius, R = c.right - b.radius, w = R - L;
    if (w <= 0) return b.x;
    var k = (x - L) % (2 * w); if (k < 0) k += 2 * w;
    return L + (k > w ? 2 * w - k : k);
  }
  PP.run({
    ready: function () { var g = G(); return !!(g && g.paddle && g.ball && g.court && g.is); },
    init: function () { var g = G(); if (g.is("menu")) g.play(); },
    score: function () { var g = G(); return g && g.score ? g.score.score : 0; },
    over: function () { var g = G(); return !!(g && g.is("menu")); },
    restart: function () { var g = G(); alvo = null; if (g.is("menu")) g.play(); },
    step: function (nivel) {
      var g = G(); if (!g || !g.is("game")) return;
      var b = g.ball, p = g.paddle, agora = performance.now();
      var atraso = nivel === "APRENDIZ" ? 260 : nivel === "MELHORANDO" ? 120 : 0;
      if ((b.dy > 0) !== (ultimoDy > 0)) {  // a bola mudou de sentido: novo erro de mira
        var e = nivel === "APRENDIZ" ? 0.75 : nivel === "MELHORANDO" ? 0.45 : nivel === "LIGADA" ? 0.25 : 0.2;
        erro = (Math.random() * 2 - 1) * e * p.w;
        if (nivel === "FOCADA") erro = (Math.random() < 0.5 ? -1 : 1) * 0.3 * p.w;
      }
      ultimoDy = b.dy;
      if (agora - ultimaLeitura >= atraso || alvo === null) {
        ultimaLeitura = agora;
        var px = (nivel === "LIGADA" || nivel === "FOCADA") ? prever(g) : null;
        alvo = (px === null ? b.x : px) + erro;
        if (b.dy <= 0 && (nivel === "LIGADA" || nivel === "FOCADA")) alvo = (g.court.left + g.court.right) / 2 * 0.4 + b.x * 0.6;
      }
      var centro = p.x + p.w / 2, zona = p.w * 0.08;
      if (alvo < centro - zona) { p.stopMovingRight(); p.moveLeft(); }
      else if (alvo > centro + zona) { p.stopMovingLeft(); p.moveRight(); }
      else { p.stopMovingLeft(); p.stopMovingRight(); }
    }
  }, { scoreEvery: 100, pad: 5, restartMs: 2000 });
})();
