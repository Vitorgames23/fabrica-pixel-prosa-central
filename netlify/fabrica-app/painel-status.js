/* Freshness policy for public status, independently testable. */
(function (root, make) {
  const api = make();
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.PainelStatus = api;
})(globalThis, function () {
  "use strict";
  const dateBRT = new Intl.DateTimeFormat("en-CA", {
    timeZone: "America/Sao_Paulo", year: "numeric", month: "2-digit", day: "2-digit",
  });
  function analisar(st, now, cached = false) {
    if (!st || typeof st !== "object" || !st.atualizado) return "sem_dados";
    const ts = typeof st.atualizado === "string" && /(?:Z|[+-][0-9]{2}:[0-9]{2})$/i.test(st.atualizado)
      ? Date.parse(st.atualizado) : NaN;
    if (!Number.isFinite(ts) || ts > now + 60000) return "sem_dados";
    if (cached) return "cache";
    if (st.data !== dateBRT.format(new Date(now)) || now - ts > 180000) return "antigo";
    return "atual";
  }
  function rotina(seg, status, state) {
    if (status === "atual" && state === "trabalhando") return "Fábrica trabalhando · confirmado pelo estado";
    const remaining = (15 * 3600 - seg + 86400) % 86400;
    if (seg >= 15 * 3600 && seg < 16 * 3600) return "Horário das 15:00 atingido · início não confirmado";
    const h = Math.floor(remaining / 3600);
    const m = Math.floor((remaining % 3600) / 60);
    return "Horário previsto do Short: 15:00 · " + h + "h " + String(m).padStart(2, "0") + "m";
  }
  return { analisar, rotina };
});
