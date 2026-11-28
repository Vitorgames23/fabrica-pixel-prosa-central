/* Pixel Prosa — bot do Hextris (21/11/2026). Gira o hexágono com MainHex.rotate(±1) (mesmo limite de
 * velocidade do teclado) para o bloco que está caindo pousar no melhor lado. APRENDIZ: gira meio no chute;
 * MELHORANDO: só procura o lado mais baixo; LIGADA: procura cor igual no topo (para estourar 3+);
 * FOCADA: cor igual + altura + gira o mínimo. Pontos = placar do próprio jogo. */
(function () {
  function W() { var f = document.getElementById("game"); return f && f.contentWindow; }
  var alvoDelta = 0, alvoBloco = null, chute = 0;
  function pilha(w, lane) { return (w.MainHex.blocks[lane] || []).filter(function (b) { return !b.deleted; }); }
  function decidir(w, nivel) {
    var cair = (w.blocks || []).filter(function (b) { return !b.settled && !b.deleted; });
    if (!cair.length) return null;
    cair.sort(function (a, b) { return a.distFromHex - b.distFromHex; });
    var bl = cair[0], pos = w.MainHex.position, melhor = 0, mc = 1e9;
    if (bl === alvoBloco) return null;
    alvoBloco = bl;
    if (nivel === "APRENDIZ" && Math.random() < 0.8) { alvoDelta = Math.floor(Math.random() * 6) - 2; return; }
    for (var d = -2; d <= 3; d++) {
      var np = ((pos + d) % 6 + 6) % 6, lane = ((6 - bl.fallingLane + np) % 6 + 6) % 6, st = pilha(w, lane), c = st.length;
      if (nivel !== "MELHORANDO" && nivel !== "APRENDIZ" && st.length) {
        var topo = st[st.length - 1].color;
        if (topo === bl.color) { c -= 3; if (st.length > 1 && st[st.length - 2].color === bl.color) c -= 3; }
      }
      if (nivel === "FOCADA") c += Math.abs(d) * 0.25;
      if (nivel === "MELHORANDO" && Math.random() < 0.15) c += Math.random() * 3;
      if (c < mc) { mc = c; melhor = d; }
    }
    alvoDelta = melhor;
  }
  PP.run({
    ready: function () { var w = W(); return !!(w && w.MainHex && typeof w.gameState !== "undefined" && (w.gameState === 0 || w.gameState === 1)); },
    init: function () { var w = W(); if (w.gameState === 0) w.resumeGame(); },
    score: function () { var w = W(); return w && typeof w.score === "number" ? w.score : 0; },
    over: function () { var w = W(); return !!(w && w.gameState === 2); },
    restart: function () { var w = W(); alvoBloco = null; alvoDelta = 0; w.init(1); w.canRestart = false; try { w.$("#gameoverscreen").fadeOut(); } catch (e) {} },
    step: function (nivel) {
      var w = W(); if (!w || w.gameState !== 1) return;
      decidir(w, nivel);
      if (alvoDelta !== 0) {
        var s = alvoDelta > 0 ? 1 : -1, antes = w.MainHex.position;
        w.MainHex.rotate(s);
        if (w.MainHex.position !== antes) alvoDelta -= s;
      }
    },
    stepMs: function () { return 40; }
  }, { scoreEvery: 50, pad: 5, restartMs: 2500, afterRestartMs: 1500 });
})();
