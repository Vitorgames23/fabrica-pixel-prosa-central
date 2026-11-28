/* Pixel Prosa — bot do campo minado (minesweeper de Ania Kubow, MIT) (21/11/2026). Clica nas casas pelo DOM
 * (click e botão direito = bandeira), SÓ com o que está aberto na tela (não espia as bombas).
 * APRENDIZ: chuta muito; MELHORANDO: abre o que é certo, chuta o resto; LIGADA: abre e marca o que é certo;
 * FOCADA: + regra de pares e chute na casa menos arriscada. Pontos do vídeo = CASAS abertas na partida.
 * Uma tentativa = um tabuleiro (bomba ou vitória). Recomeçar = recarregar a página do jogo. */
(function () {
  var N = 10;
  function F() { return document.getElementById("game"); }
  function D() { var f = F(); return f && f.contentDocument; }
  function celulas() { var d = D(); return d ? Array.prototype.slice.call(d.querySelectorAll(".grid > div")) : []; }
  function viz(i) { var r = Math.floor(i / N), c = i % N, v = []; for (var dr = -1; dr <= 1; dr++) for (var dc = -1; dc <= 1; dc++) {
    if (!dr && !dc) continue; var rr = r + dr, cc = c + dc; if (rr >= 0 && rr < N && cc >= 0 && cc < N) v.push(rr * N + cc); } return v; }
  function estado(cs) { return cs.map(function (e) { var ab = e.classList.contains("checked") && e.innerHTML.indexOf("💣") < 0;
    return { ab: ab, n: ab ? (parseInt(e.innerHTML, 10) || 0) : -1, fl: e.classList.contains("flag") }; }); }
  function abrir(e) { e.click(); }
  function marcar(e) { if (e.oncontextmenu) e.oncontextmenu({ preventDefault: function () {} }); }
  function regras(s, comMarca) {
    for (var i = 0; i < s.length; i++) {
      if (!s[i].ab || s[i].n <= 0) continue;
      var v = viz(i), U = v.filter(function (j) { return !s[j].ab && !s[j].fl; }), fl = v.filter(function (j) { return s[j].fl; }).length;
      if (!U.length) continue;
      if (s[i].n === fl) return { tipo: "abrir", i: U[0] };
      if (comMarca && s[i].n === fl + U.length) return { tipo: "marcar", i: U[0] };
    }
    return null;
  }
  function pares(s) {
    for (var i = 0; i < s.length; i++) {
      if (!s[i].ab || s[i].n <= 0) continue;
      var vi = viz(i), Ui = vi.filter(function (j) { return !s[j].ab && !s[j].fl; }), ri = s[i].n - vi.filter(function (j) { return s[j].fl; }).length;
      if (!Ui.length) continue;
      for (var k = 0; k < s.length; k++) {
        if (k === i || !s[k].ab || s[k].n <= 0) continue;
        var vk = viz(k), Uk = vk.filter(function (j) { return !s[j].ab && !s[j].fl; }), rk = s[k].n - vk.filter(function (j) { return s[j].fl; }).length;
        if (!Uk.length || !Ui.every(function (j) { return Uk.indexOf(j) >= 0; })) continue;
        var resto = Uk.filter(function (j) { return Ui.indexOf(j) < 0; });
        if (!resto.length) continue;
        if (rk === ri) return { tipo: "abrir", i: resto[0] };
        if (rk - ri === resto.length) return { tipo: "marcar", i: resto[0] };
      }
    }
    return null;
  }
  function chute(s, esperto) {
    var fech = []; for (var i = 0; i < s.length; i++) if (!s[i].ab && !s[i].fl) fech.push(i);
    if (!fech.length) return null;
    if (!esperto) return { tipo: "abrir", i: fech[Math.floor(Math.random() * fech.length)] };
    var melhor = null, mr = 9;
    fech.forEach(function (j) { var r = 0.2, cont = 0;
      viz(j).forEach(function (k) { if (s[k].ab && s[k].n > 0) { var vk = viz(k), U = vk.filter(function (x) { return !s[x].ab && !s[x].fl; }).length,
        fl = vk.filter(function (x) { return s[x].fl; }).length; if (U) { r = Math.max(cont ? r : 0, (s[k].n - fl) / U); cont++; } } });
      if (r < mr || (r === mr && Math.random() < 0.3)) { mr = r; melhor = j; } });
    return { tipo: "abrir", i: melhor };
  }
  var recarregando = false;
  PP.run({
    ready: function () { return celulas().length === N * N; },
    init: function () {},
    score: function () { return estado(celulas()).filter(function (x) { return x.ab; }).length; },
    over: function () { var d = D(); var r = d && d.getElementById("result"); return !recarregando && !!(r && r.innerHTML.trim()); },
    restart: function () { recarregando = true; F().contentWindow.location.reload();
      var iv = setInterval(function () { if (celulas().length === N * N && !(D().getElementById("result").innerHTML.trim())) { recarregando = false; clearInterval(iv); } }, 100); },
    step: function (nivel) {
      if (recarregando) return;
      var cs = celulas(); if (cs.length !== N * N) return;
      var s = estado(cs), aberto = s.some(function (x) { return x.ab; }), a = null;
      if (!aberto) a = { tipo: "abrir", i: Math.floor(Math.random() * N * N) };
      else if (nivel === "APRENDIZ") a = Math.random() < 0.5 ? chute(s, false) : regras(s, false) || chute(s, false);
      else if (nivel === "MELHORANDO") a = regras(s, false) || chute(s, false);
      else if (nivel === "LIGADA") a = regras(s, true) || chute(s, false);
      else a = regras(s, true) || pares(s) || chute(s, true);
      if (!a) return;
      if (a.tipo === "abrir") abrir(cs[a.i]); else marcar(cs[a.i]);
    },
    stepMs: function () { return 650; }
  }, { scoreEvery: 10, pad: 3, restartMs: 2500, afterRestartMs: 1200 });
})();
