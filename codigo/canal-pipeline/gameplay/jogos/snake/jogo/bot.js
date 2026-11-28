/* Pixel Prosa — bot do JavaScript-Snake (21/11/2026), pelo modo IA oficial do jogo (moveSnakeWithAI).
 * A cada passo o jogo pergunta a direção. APRENDIZ: vai reto na comida e às vezes se distrai; MELHORANDO:
 * só evita bater no passo seguinte; LIGADA: caminho mais curto (BFS) até a comida; FOCADA: BFS e só entra
 * se sobrar espaço para o corpo (flood fill), senão foge para a área maior. Pontos = comidas (tamanho - 1). */
(function () {
  function W() { var f = document.getElementById("game"); return f && f.contentWindow; }
  var nivelAtual = "APRENDIZ";
  var DR = [-1, 0, 1, 0], DC = [0, 1, 0, -1];
  function livre(g, r, c) { return g[r] !== undefined && g[r][c] !== undefined && g[r][c] <= 0; }
  function comida(g) { for (var r = 0; r < g.length; r++) for (var c = 0; c < g[r].length; c++) if (g[r][c] < 0) return [r, c]; return null; }
  function area(g, r0, c0, lim) {
    var vis = {}, fila = [[r0, c0]], n = 0; vis[r0 + "," + c0] = 1;
    while (fila.length && n < lim) {
      var p = fila.shift(); n++;
      for (var d = 0; d < 4; d++) { var r = p[0] + DR[d], c = p[1] + DC[d], k = r + "," + c;
        if (!vis[k] && livre(g, r, c)) { vis[k] = 1; fila.push([r, c]); } }
    }
    return n;
  }
  function bfs(g, r0, c0, alvo) {
    var prev = {}, fila = [[r0, c0]], k0 = r0 + "," + c0; prev[k0] = null;
    while (fila.length) {
      var p = fila.shift();
      if (p[0] === alvo[0] && p[1] === alvo[1]) {
        var k = p[0] + "," + p[1], primeiro = null;
        while (prev[k] && prev[k].k !== k0) k = prev[k].k;
        return prev[k] ? prev[k].d : null;
      }
      for (var d = 0; d < 4; d++) { var r = p[0] + DR[d], c = p[1] + DC[d], kk = r + "," + c;
        if (!(kk in prev) && livre(g, r, c)) { prev[kk] = { k: p[0] + "," + p[1], d: d }; fila.push([r, c]); } }
    }
    return null;
  }
  window.ppSnakeIA = function (a) {
    var g = a.grid, h = a.snakeHead, r0 = h.row, c0 = h.col, cur = a.currentDirection, f = comida(g);
    var len = (W() && W().ppLen) || 1, nv = nivelAtual, seguras = [];
    for (var d = 0; d < 4; d++) if (livre(g, r0 + DR[d], c0 + DC[d]) && (cur < 0 || Math.abs(d - cur) !== 2)) seguras.push(d);
    var escolha = cur < 0 ? 0 : cur;
    if (nv === "APRENDIZ" || nv === "MELHORANDO") {
      var melhor = null, md = 1e9;
      for (d = 0; d < 4; d++) {
        if (cur >= 0 && Math.abs(d - cur) === 2) continue;
        if (nv === "MELHORANDO" && seguras.indexOf(d) < 0) continue;
        if (nv === "APRENDIZ" && seguras.indexOf(d) < 0 && Math.random() < 0.9) continue;
        var dist = f ? Math.abs(r0 + DR[d] - f[0]) + Math.abs(c0 + DC[d] - f[1]) : 0;
        if (dist < md) { md = dist; melhor = d; }
      }
      if (nv === "APRENDIZ" && Math.random() < 0.08 && seguras.length) melhor = seguras[Math.floor(Math.random() * seguras.length)];
      if (melhor !== null) escolha = melhor;
    } else {
      var dBfs = f ? bfs(g, r0, c0, f) : null, ok = dBfs !== null;
      if (ok && nv === "FOCADA") {
        var r1 = r0 + DR[dBfs], c1 = c0 + DC[dBfs], v = g[r1][c1]; g[r1][c1] = 1;
        ok = area(g, r1, c1, len + 30) >= Math.min(len + 10, 400); g[r1][c1] = v;
      }
      if (ok) escolha = dBfs;
      else {
        var ma = -1;
        for (var i = 0; i < seguras.length; i++) { var dd = seguras[i], rr = r0 + DR[dd], cc = c0 + DC[dd], vv = g[rr][cc];
          g[rr][cc] = 1; var ar = area(g, rr, cc, 2000); g[rr][cc] = vv; if (ar > ma) { ma = ar; escolha = dd; } }
      }
    }
    a.setDirection(escolha);
  };
  PP.run({
    ready: function () { var w = W(); return !!(w && w.ppPronto && w.ppIniciar); },
    init: function () { var w = W(); w.ppMorreu = false; w.ppLen = 1; w.ppIniciar(); },
    score: function () { var w = W(); return w ? Math.max(0, Math.round(((w.ppLen || 1) - 1) / 5)) : 0; },  // cada comida = +5 blocos no jogo
    over: function () { var w = W(); return !!(w && w.ppMorreu); },
    step: function (nivel) { nivelAtual = nivel; },
    restart: function () { var w = W(); w.ppMorreu = false; w.ppLen = 1; w.ppIniciar(); }
  }, { scoreEvery: 5, pad: 3, restartMs: 1800 });
})();
