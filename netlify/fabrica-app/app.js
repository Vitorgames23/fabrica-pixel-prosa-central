// Pixel Prosa – Fábrica (PWA, só leitura). Lê data/status.json, agenda.json e ultimo.json a cada 30 s.
(() => {
  const ETAPAS = [
    ["pauta", "Pauta", "#3b82f6", "Farelo", "farejando o tema…"],
    ["roteiro", "Roteiro", "#a855f7", "Tinta", "esperando a pauta…"],
    ["narracao", "Narração", "#ec4899", "Eco", "esperando o roteiro…"],
    ["cenas", "Cenas", "#f97316", "Lente", "esperando o trailer…"],
    ["montagem", "Montagem", "#06b6d4", "Tesoura", "esperando voz e cenas…"],
    ["shorts", "Shorts", "#84cc16", "Selo", "esperando o Short…"],
    ["thumbnail", "Thumbnail", "#ef4444", "Pincel", "esperando o QA…"],
    ["agenda", "Agenda", "#14b8a6", "Ronda", "esperando o fechamento…"],
  ];
  const CAT_COR = { "Teoria de trailer": "#f97316", "Teoria": "#f97316", "Minecraft": "#84cc16",
    "Gameplay": "#06b6d4", "Jogo de celular": "#06b6d4" };
  const rootPath = (() => {
    const p = location.pathname || "/";
    if (p.endsWith("/")) return p;
    if (/\.[a-z0-9]+$/i.test(p.split("/").pop() || "")) return p.replace(/\/[^/]+$/, "/");
    return p + "/";
  })();
  const BASE = rootPath + "data/";
  const BLOQ_TITULO = /\broblox\b|\bgta[\s_-]*(6|vi)\b|grand\s+theft\s+auto[\s:_-]*(6|vi)\b/i;
  function publicoOk(v) {
    const t = (v && (v.titulo || v.tema || "")) + " " + (v && v.url || "");
    return !BLOQ_TITULO.test(t);
  }
  const POLL_MS = 30000;
  const notasDone = {};
  const $ = (s) => document.querySelector(s);
  const esc = (t) => String(t ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const meta = (id) => ETAPAS.find((x) => x[0] === id) || [id, id, "#94a3b8", id, "esperando…"];
  const PUBLIC_VIDEO = /^(https:\/\/(?:www\.)?(?:youtube\.com|youtu\.be)\/\S+)$/i;

  const mesas = $("#mesas"), lista = $("#etapas-lista");
  ETAPAS.forEach(([id, nome, cor, persona, idle], i) => {
    const m = document.createElement("div");
    m.className = "mesa espera"; m.id = "m-" + id;
    m.innerHTML = `<div class="balao">…</div>
      <div class="cena"><span class="sprite robo" style="background-image:url(assets/robo_${id}.png)"></span>
      <span class="sprite movel"></span><span class="sprite selo"></span></div>
      <div class="ident"><span class="persona">${esc(persona)}</span><span class="badge-ia" title="inteligência artificial própria desta mesa">IA própria</span></div>
      <div class="tag" style="background:${cor}">${i + 1} · ${nome}</div>
      <div class="nota">${esc(idle)}</div>
      <div class="barra"><i style="background-color:${cor}"></i></div><div class="pct">0%</div>`;
    mesas.appendChild(m);
    const l = document.createElement("div");
    l.id = "l-" + id; l.className = "espera";
    l.innerHTML = `<span class="bola"></span><span class="lab"><b>${esc(persona)}</b><i class="badge-ia">IA</i><small>${i + 1}. ${esc(nome)}</small></span><span class="st">—</span>`;
    lista.appendChild(l);
  });

  document.querySelectorAll("nav a").forEach((a) => {
    a.addEventListener("click", () => {
      document.querySelectorAll("nav a").forEach((x) => x.classList.toggle("ativo", x === a));
    });
  });

  function linhaNota(e) {
    const idle = meta(e.id)[4];
    if (e.estado === "pronto") return e.nota || notasDone[e.id] || e.mensagem || "pronto!";
    if (e.estado === "erro") return "⚠ " + (e.erro || e.mensagem || "deu ruim");
    if (e.estado === "trabalhando") return e.mensagem || "trabalhando…";
    return idle;
  }

  function moverVitor(alvo, texto) {
    const v = $("#vitor"), chao = document.querySelector(".chao");
    $("#vitor-balao").textContent = texto;
    v.classList.toggle("parado", !alvo);
    if (!alvo) { v.style.left = ""; v.style.top = ""; v.style.bottom = ""; return; }
    const r = alvo.getBoundingClientRect(), c = chao.getBoundingClientRect();
    v.classList.add("parado");
    v.style.left = "0px";
    v.style.top = Math.max(4, r.top - c.top + 16) + "px";
    v.style.bottom = "auto";
  }

  function render(st) {
    const etapas = st.etapas || [];
    let soma = 0;
    etapas.forEach((e) => {
      const m = document.getElementById("m-" + e.id); if (!m) return;
      if (e.nota) notasDone[e.id] = e.nota;
      m.className = "mesa " + (e.estado || "espera") + (e.id === st.etapa_atual ? " ativa" : "");
      const nota = linhaNota(e);
      const bol = e.estado === "pronto" ? nota : e.estado === "erro" ? (e.mensagem || "erro") : (e.mensagem || nota);
      m.querySelector(".balao").textContent = bol;
      m.querySelector(".balao").title = bol;
      const elNota = m.querySelector(".nota");
      elNota.textContent = nota;
      elNota.title = nota;
      const p = Math.max(0, Math.min(100, e.progresso || 0));
      m.querySelector(".barra i").style.width = p + "%";
      m.querySelector(".pct").textContent = p + "%";
      const l = document.getElementById("l-" + e.id);
      l.className = e.estado || "espera";
      l.querySelector(".st").textContent = e.estado === "pronto" ? "✔" : e.estado === "erro" ? "⚠" : p ? p + "%" : "—";
      l.title = e.estado === "erro" ? (e.erro || e.mensagem || "erro") : "";
      soma += p;
    });
    const geral = etapas.length ? Math.round(soma / etapas.length) : 0;
    $("#barra-geral").style.width = geral + "%";
    const est = st.estado_geral || "espera";
    const chip = $("#chip");
    chip.className = "chip " + est;
    chip.textContent = { espera: "Fábrica em espera", trabalhando: "Trabalhando…", pronto: "Tudo pronto ✔", erro: "Parou com erro" }[est] || est;
    $("#msg-geral").textContent = `${geral}% · ${st.mensagem || ""}`;
    $("#sub").textContent = `${st.data || ""}${st.titulo ? " · " + st.titulo : ""}`;
    $("#atualizado").textContent = st.atualizado ? "atualizado " + new Date(st.atualizado).toLocaleTimeString("pt-BR", { timeZone: "America/Sao_Paulo" }) + " BRT" : "";
    renderCanais(st);
    const atual = st.etapa_atual && document.getElementById("m-" + st.etapa_atual);
    if (est === "pronto") moverVitor(null, "Short pronto! 🚀");
    else if (est === "erro") moverVitor(atual, "eita, deu ruim aqui…");
    else if (atual) moverVitor(atual, "de olho: " + meta(st.etapa_atual)[3] + " 👀");
    else moverVitor(null, "Fábrica em espera ☕");
    renderLinha(st);
  }

  const EST_ICON = { inicio: "🟢", trabalhando: "⚙️", pronto: "✅", erro: "🟥", fim: "🏁", publicado: "📺", espera: "⏸" };
  function hojeBRT() {
    return new Intl.DateTimeFormat("en-CA", { timeZone: "America/Sao_Paulo" }).format(new Date());
  }
  function renderLinha(st) {
    const ol = $("#linha-lista"); ol.innerHTML = "";
    const evs = (st.eventos || []).slice(-25).reverse();
    evs.forEach((ev) => {
      const li = document.createElement("li");
      li.className = "ev " + (ev.estado || "");
      const quem = ev.mesa ? meta(ev.mesa)[3] : "Fábrica";
      li.innerHTML = `<span class="hora">${esc(ev.hora || "")}</span><span class="ico">${EST_ICON[ev.estado] || "•"}</span>
        <span class="txt"><b>${esc(quem)}</b> ${esc(ev.msg || ev.estado || "")}</span>`;
      ol.appendChild(li);
    });
    if (!evs.length) ol.innerHTML = `<li class="muted">${st.data === hojeBRT() ? "run de hoje ainda sem eventos" : "o run de hoje ainda não começou (último: " + esc(st.data || "—") + ")"}</li>`;
  }

  function renderContagem() {
    const el = $("#contagem"); if (!el) return;
    const agora = new Date();
    const p = Object.fromEntries(new Intl.DateTimeFormat("en-GB", { timeZone: "America/Sao_Paulo", hour12: false,
      year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", second: "2-digit" })
      .formatToParts(agora).map((x) => [x.type, x.value]));
    const segAgora = (+p.hour % 24) * 3600 + (+p.minute) * 60 + (+p.second);
    el.textContent = PainelStatus.rotina(segAgora, fonteStatus, ultimoEstado);
    el.className = "contagem" + (fonteStatus === "atual" && ultimoEstado === "trabalhando" ? " agora" : "");
  }

  function thumbOk(t) { return t && !/^https?:/i.test(t) && !t.includes(".."); }
  function renderHist(h) {
    const ol = $("#hist-lista"); ol.innerHTML = "";
    (h.videos || []).filter(publicoOk).slice(0, 7).forEach((v) => {
      const link = PUBLIC_VIDEO.test(v.url || "") ? v.url : "";
      const li = document.createElement("li");
      const p = String(v.data || "").split("-");
      li.innerHTML = `${thumbOk(v.thumb) ? `<img src="${esc(v.thumb)}" alt="">` : '<span class="semthumb"></span>'}
        <div><span class="tipo ${v.tipo === "longo" ? "longo" : "short"}">${v.tipo === "longo" ? "LONGO" : "SHORT"}</span>
        <small class="muted">${esc(p[2] || "")}/${esc(p[1] || "")}</small>
        <div class="t">${link ? `<a href="${esc(link)}" target="_blank" rel="noopener">${esc(v.titulo)}</a>` : esc(v.titulo)}</div></div>`;
      ol.appendChild(li);
    });
    if (!ol.children.length) ol.innerHTML = '<li class="muted">nada publicado ainda</li>';
    const L = h.ultimo_longo;
    if (L) {
      $("#longo-titulo").textContent = L.titulo || "—";
      const link = PUBLIC_VIDEO.test(L.url || "") ? L.url : "";
      $("#longo-info").innerHTML = link ? `${esc(L.data || "")} · <a href="${esc(link)}" target="_blank" rel="noopener">${esc(link.replace(/^https:\/\//, ""))}</a>` : esc(L.data || "");
      const a = $("#longo-link"); if (link) a.href = link; else a.removeAttribute("href");
      const img = $("#longo-thumb");
      if (thumbOk(L.thumb)) { img.onerror = () => { img.style.display = "none"; }; img.onload = () => { img.style.display = "block"; }; img.src = L.thumb + "?t=" + Date.now(); img.alt = L.titulo || ""; }
    } else {
      $("#longo-titulo").textContent = "nenhum vídeo longo ainda";
    }
  }

  const CANAL_NOME = { pixel: "Pixel Prosa · 15h", anime: "Vitor Games · 17h", manga: "Vitormax tv · 19h" };
  function renderFabricas(fab) {
    const box = $("#fabricas-lista"); if (!box) return;
    if (!fab || !Array.isArray(fab.fabricas)) {
      box.innerHTML = '<p class="muted">sem retrato unificado ainda</p>';
      return;
    }
    const fonte = $("#fabricas-fonte");
    if (fonte) {
      const q = fab.quadro || {};
      fonte.textContent = "Fonte única: repo central · tarefas abertas " +
        (q.abertas || 0) + " · em andamento " + (q.em_andamento || 0);
    }
    box.innerHTML = "";
    fab.fabricas.forEach((f) => {
      const art = document.createElement("article");
      art.className = "fab-card " + (f.id || "");
      const selo = f.publica ? "publica" : "nao-publica";
      const seloTxt = f.publica ? "publica no YouTube" :
        (f.publicacao_manual === true ? "publica no YouTube com aprovação" : "não publica");
      let canais = "";
      (f.canais || []).forEach((c) => {
        canais += `<li><span class="sigla">${esc((c.canal || "").toUpperCase())}</span>
          <div><span class="est ${esc(c.estado || "")}">${esc(c.estado || "?")}</span>
          <div class="muted">${esc(c.executor_nome || c.executor || "")} · ${esc(c.horario || "")}</div></div></li>`;
      });
      let hands = "";
      (f.handoffs_hoje || []).forEach((h) => {
        hands += `<li><span class="est ${esc(h.estado || "")}">${esc(h.tipo || "")}/${esc(h.estado || "")}</span>
          <div>${esc(h.canal || "")} · ${esc(h.formato || "")}<div class="muted">${esc(h.resumo || "")}</div></div></li>`;
      });
      const corpoCanais = canais ? `<ul class="fab-canais">${canais}</ul>` : "";
      const corpoHands = hands ? `<ul class="fab-hands">${hands}</ul>` : (f.id === "chatgpt-auxiliar" ? `<p class="muted">${esc(f.resumo || "sem handoff hoje")}</p>` : "");
      art.innerHTML = `<header><b>${esc(f.nome || f.id || "")}</b> <span class="selo ${selo}">${esc(seloTxt)}</span></header>
        <p class="muted pequeno">${esc(f.papel || "")}</p>
        ${corpoCanais}${corpoHands}`;
      box.appendChild(art);
    });
    const diario = fab.diario || [];
    if (diario.length) {
      const ul = document.createElement("ol");
      ul.className = "fab-diario";
      diario.slice(0, 4).forEach((e) => {
        const li = document.createElement("li");
        li.innerHTML = `<span class="muted">${esc((e.quando || "").slice(11, 16))} · ${esc(e.agente || "")}</span> ${esc(e.resumo || "")}`;
        ul.appendChild(li);
      });
      const h = document.createElement("h3");
      h.className = "fab-h3";
      h.textContent = "Diário recente";
      box.appendChild(h);
      box.appendChild(ul);
    }
  }

    function renderCanais(st) {
    const ol = $("#canais-lista"); if (!ol) return;
    const rows = st.canais || [];
    ol.innerHTML = "";
    if (!rows.length) { ol.innerHTML = '<li class="muted">sem estado dos canais ainda</li>'; return; }
    rows.forEach((c) => {
      const li = document.createElement("li");
      const est = c.estado || "?";
      li.innerHTML = `<span class="sigla">${esc((c.canal || "").toUpperCase())}</span>
        <div><span class="est ${esc(est)}">${esc(est)}</span>
        <div class="muted">${esc(CANAL_NOME[c.canal] || c.horario || "")}${c.mensagem ? " · " + esc(c.mensagem) : ""}</div></div>`;
      ol.appendChild(li);
    });
    if (st.loops && st.loops.producao === false) {
      const li = document.createElement("li");
      li.innerHTML = '<span class="est">AVISO</span> <div>loop de produção parado no computador da fábrica</div>';
      ol.appendChild(li);
    }
  }

  async function getJSON(url) {
    const r = await fetch(url + (url.includes("?") ? "&" : "?") + "t=" + Date.now(), { cache: "no-store" });
    if (!r.ok) throw new Error(r.status);
    return r.json();
  }

  function renderAgenda(ag) {
    const ol = $("#agenda-lista"); ol.innerHTML = "";
    const hoje = hojeBRT();
    (ag.dias || []).filter(publicoOk).slice(0, 7).forEach((d) => {
      const parts = String(d.data || "").split("-");
      const dd = parts[2] || "—", mm = parts[1] || "—";
      const li = document.createElement("li");
      if (d.data === hoje) li.className = "hoje";
      const cat = d.categoria || d.tipo || "";
      li.innerHTML = `<div class="dia">${esc(dd)}/${esc(mm)}<small>${esc((d.dia_semana || "").slice(0, 3))} ${esc(d.horario || "")}</small></div>
        <div><span class="cat" style="background:${CAT_COR[cat] || "#94a3b8"}">${esc(cat)}</span><div>${esc(d.tema)}</div></div>`;
      ol.appendChild(li);
    });
    if (!ol.children.length) ol.innerHTML = '<li class="muted">sem agenda ainda</li>';
  }

  function renderUltimo(u) {
    if (!u) return;
    $("#ult-titulo").textContent = u.titulo || "—";
    const link = PUBLIC_VIDEO.test(u.url || "") ? u.url : "";
    const data = u.data || "";
    $("#ult-info").innerHTML = link
      ? `${esc(data)}${data ? " · " : ""}<a href="${esc(link)}" target="_blank" rel="noopener">${esc(link.replace(/^https:\/\//, ""))}</a>`
      : esc(data || "");
    const a = $("#ult-link");
    if (link) { a.href = link; a.removeAttribute("aria-disabled"); }
    else { a.removeAttribute("href"); }
    const img = $("#ult-thumb");
    if (u.thumb && !/^https?:/i.test(u.thumb) && !u.thumb.includes("..")) {
      img.onerror = () => { img.style.display = "none"; };
      img.onload = () => { img.style.display = "block"; };
      img.src = u.thumb + (u.thumb.includes("?") ? "&" : "?") + "t=" + Date.now();
      img.alt = u.titulo || "thumbnail";
    }
  }

  let fonteStatus = "sem_dados", ultimoEstado = null;
  function mostrarFonte(status) {
    const mensagens = {
      atual: "Estado recente · consulta a cada 30 s",
      antigo: "Dados antigos · atividade atual não confirmada",
      cache: "Offline · última cópia salva, sem confirmação ao vivo",
      sem_dados: "Sem dados atuais do executor",
    };
    $("#conexao").textContent = mensagens[status];
    if (status !== "atual") {
      const chip = $("#chip");
      chip.textContent = status === "sem_dados" ? "Estado não confirmado" : "Histórico, não ao vivo";
      chip.className = "chip espera";
      moverVitor(null, "Sem atividade confirmada.");
      document.querySelectorAll(".mesa.ativa").forEach(m => m.classList.remove("ativa"));
    }
    renderContagem();
  }
  async function tick() {
    try {
      const resposta = await fetch(BASE + "status.json?t=" + Date.now(), { cache: "no-store" });
      if (!resposta.ok) throw new Error(resposta.status);
      const st = await resposta.json();
      fonteStatus = PainelStatus.analisar(st, Date.now(), resposta.headers.get("X-Pixel-Cache") === "1");
      if (fonteStatus !== "sem_dados") render(st);
      ultimoEstado = st && st.estado_geral;
      mostrarFonte(fonteStatus);
    } catch (e) {
      fonteStatus = ultimoEstado ? "cache" : "sem_dados";
      mostrarFonte(fonteStatus);
    }
    try { renderAgenda(await getJSON(BASE + "agenda.json")); } catch (e) { /* sem agenda */ }
    try { renderUltimo(await getJSON(BASE + "ultimo.json")); } catch (e) { /* sem último */ }
    try { renderHist(await getJSON(BASE + "historico.json")); } catch (e) { /* sem histórico */ }
    try { renderFabricas(await getJSON(BASE + "fabricas.json")); } catch (e) { /* sem retrato unificado */ }
    try {
      const notas = await getJSON(BASE + "notas.json");
      Object.assign(notasDone, notas || {});
    } catch (e) { /* sem notas */ }
  }

  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("sw.js", { updateViaCache: "none" }).catch(() => { /* offline shell opcional */ });
  }

  window.addEventListener("resize", () => tick());
  tick();
  setInterval(tick, POLL_MS);
  renderContagem();
  setInterval(renderContagem, 1000);
})();
