/* Pixel Prosa — bot da raquete ESQUERDA no javascript-pong (21/11/2026). A direita é a IA do próprio jogo.
 * Mexe com moveUp/moveDown (mesma velocidade do teclado). APRENDIZ: segue a bola atrasado e torto;
 * MELHORANDO: segue a bola; LIGADA: prevê onde a bola chega (com quique); FOCADA: prevê com mira fina.
 * Pontos do vídeo = REBATIDAS do bot na partida; uma tentativa = uma partida (até alguém fazer 9). */
(function () {
  function W() { var f = document.getElementById("game"); return f && f.contentWindow; }
  function P() { var w = W(); return w && w.pong; }
  var jogando = false, rebatidas = 0, dxAnt = 0, erro = 0, ultima = 0, alvo = null;
  function prever(p) {
    var b = p.ball, pad = p.leftPaddle, top = p.cfg.wallWidth + b.radius, bot = p.height - p.cfg.wallWidth - b.radius;
    if (b.dx >= 0) return null;
    var t = (b.x - (pad.x + pad.width + b.radius)) / -b.dx; if (t < 0) return b.y;
    var y = b.y + b.dy * t, h = bot - top, k = (y - top) % (2 * h); if (k < 0) k += 2 * h;
    return top + (k > h ? 2 * h - k : k);
  }
  PP.run({
    ready: function () { var p = P(); return !!(p && p.leftPaddle && p.ball && p.startSinglePlayer); },
    init: function () { var p = P(); rebatidas = 0; p.startSinglePlayer(); jogando = true; },
    score: function () { return rebatidas; },
    over: function () { var p = P(); return jogando && p && !p.playing; },
    restart: function () { var p = P(); rebatidas = 0; dxAnt = 0; alvo = null; p.startSinglePlayer(); jogando = true; },
    step: function (nivel) {
      var p = P(); if (!p || !p.playing) return;
      var b = p.ball, pad = p.leftPaddle, agora = performance.now();
      if (dxAnt < 0 && b.dx > 0 && b.x < p.width / 2) rebatidas++;
      if ((b.dx < 0) !== (dxAnt < 0)) {
        var e = nivel === "APRENDIZ" ? 0.95 : nivel === "MELHORANDO" ? 0.6 : nivel === "LIGADA" ? 0.4 : 0.3;
        erro = (Math.random() * 2 - 1) * e * pad.height;
      }
      dxAnt = b.dx;
      var atraso = nivel === "APRENDIZ" ? 250 : nivel === "MELHORANDO" ? 110 : 0;
      if (agora - ultima >= atraso || alvo === null) {
        ultima = agora;
        var py = (nivel === "LIGADA" || nivel === "FOCADA") ? prever(p) : null;
        if (b.dx > 0) py = (nivel === "LIGADA" || nivel === "FOCADA") ? p.height / 2 : b.y;
        alvo = (py === null ? b.y : py) + erro;
      }
      var c = pad.y + pad.height / 2, zona = pad.height * 0.12;
      if (alvo < c - zona) { pad.stopMovingDown(); pad.moveUp(); }
      else if (alvo > c + zona) { pad.stopMovingUp(); pad.moveDown(); }
      else { pad.stopMovingUp(); pad.stopMovingDown(); }
    }
  }, { scoreEvery: 5, pad: 3, restartMs: 2500 });
})();
