/* Pixel Prosa — bot do 2048 (21/11/2026). Joga DE VERDADE pelo GameManager do jogo (gm.move).
 * APRENDIZ: metade das jogadas aleatórias; MELHORANDO: olha 1 jogada; LIGADA: expectimax 2;
 * FOCADA: expectimax 3. Pontos = placar do próprio jogo. */
(function () {
  function G() { var f = document.getElementById("game"); return f && f.contentWindow; }
  function gm() { var w = G(); return w && w.gm; }
  function board(m) {
    var b = [];
    for (var y = 0; y < 4; y++) { b.push([]); for (var x = 0; x < 4; x++) { var t = m.grid.cells[x][y]; b[y].push(t ? t.value : 0); } }
    return b;
  }
  // dir do jogo: 0 cima, 1 direita, 2 baixo, 3 esquerda
  function slide(row) {
    var r = row.filter(function (v) { return v; }), out = [], sc = 0;
    for (var i = 0; i < r.length; i++) {
      if (i + 1 < r.length && r[i] === r[i + 1]) { out.push(r[i] * 2); sc += r[i] * 2; i++; } else out.push(r[i]);
    }
    while (out.length < 4) out.push(0);
    return [out, sc];
  }
  function mover(b, d) {
    var n = [[0,0,0,0],[0,0,0,0],[0,0,0,0],[0,0,0,0]], sc = 0, mudou = false;
    for (var i = 0; i < 4; i++) {
      var linha = [];
      for (var k = 0; k < 4; k++) {
        if (d === 3) linha.push(b[i][k]); else if (d === 1) linha.push(b[i][3 - k]);
        else if (d === 0) linha.push(b[k][i]); else linha.push(b[3 - k][i]);
      }
      var r = slide(linha); sc += r[1];
      for (k = 0; k < 4; k++) {
        var v = r[0][k], y, x;
        if (d === 3) { y = i; x = k; } else if (d === 1) { y = i; x = 3 - k; } else if (d === 0) { y = k; x = i; } else { y = 3 - k; x = i; }
        n[y][x] = v; if (v !== b[y][x]) mudou = true;
      }
    }
    return { b: n, sc: sc, mudou: mudou };
  }
  var PESO = [[65536, 32768, 16384, 8192], [512, 1024, 2048, 4096], [256, 128, 64, 32], [2, 4, 8, 16]];
  function aval(b) {
    var s = 0, vaz = 0;
    for (var y = 0; y < 4; y++) for (var x = 0; x < 4; x++) { s += b[y][x] * PESO[y][x]; if (!b[y][x]) vaz++; }
    return s + vaz * 20000;
  }
  function vazias(b) { var v = []; for (var y = 0; y < 4; y++) for (var x = 0; x < 4; x++) if (!b[y][x]) v.push([y, x]); return v; }
  function maxNo(b, prof) {
    if (prof === 0) return aval(b);
    var best = -1;
    for (var d = 0; d < 4; d++) { var m = mover(b, d); if (m.mudou) best = Math.max(best, chance(m.b, prof)); }
    return best < 0 ? aval(b) - 1e7 : best;
  }
  function chance(b, prof) {
    var v = vazias(b); if (!v.length) return aval(b);
    if (v.length > 6 && prof > 1) prof = 1; // tabuleiro aberto: não precisa ir fundo
    var tot = 0;
    for (var i = 0; i < v.length; i++) {
      var y = v[i][0], x = v[i][1];
      b[y][x] = 2; tot += 0.9 * maxNo(b, prof - 1);
      b[y][x] = 4; tot += 0.1 * maxNo(b, prof - 1);
      b[y][x] = 0;
    }
    return tot / v.length;
  }
  function escolher(b, nivel) {
    var validas = [];
    for (var d = 0; d < 4; d++) if (mover(b, d).mudou) validas.push(d);
    if (!validas.length) return -1;
    if (nivel === "APRENDIZ" && Math.random() < 0.5) return validas[Math.floor(Math.random() * validas.length)];
    var prof = nivel === "APRENDIZ" || nivel === "MELHORANDO" ? 1 : nivel === "LIGADA" ? 2 : 3;
    var melhor = validas[0], mv = -Infinity;
    for (var i = 0; i < validas.length; i++) {
      var m = mover(b, validas[i]);
      var v = prof === 1 ? aval(m.b) : chance(m.b, prof - 1);
      if (nivel === "MELHORANDO" && Math.random() < 0.12) v = Math.random() * 1e6; // ainda erra às vezes
      if (v > mv) { mv = v; melhor = validas[i]; }
    }
    return melhor;
  }
  PP.run({
    ready: function () { var m = gm(); return !!(m && m.grid); },
    init: function () {},
    score: function () { var m = gm(); return m ? m.score : 0; },
    over: function () { var m = gm(); return !!(m && m.over); },
    step: function (nivel) {
      var m = gm(); if (!m || m.over) return;
      if (m.won && !m.keepPlaying) { m.keepPlaying = true; m.actuator.continueGame(); }
      var d = escolher(board(m), nivel);
      if (d >= 0) m.move(d);
    },
    stepMs: function (nivel) { return nivel === "APRENDIZ" ? 140 : 115; },
    restart: function () { var m = gm(); m.restart(); }
  }, { scoreEvery: 500, pad: 6, restartMs: 1800 });
})();
