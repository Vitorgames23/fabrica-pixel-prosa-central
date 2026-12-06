"use strict";
const form = document.getElementById("revisao");
const resultado = document.getElementById("resultado");
const campo = (id) => document.getElementById(id);
const hash = /^[a-f0-9]{64}$/;
const btn = form.querySelector("button");
function hex(bytes) {
  return Array.from(new Uint8Array(bytes), (n) => n.toString(16).padStart(2, "0")).join("");
}
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (btn.disabled) return;
  btn.disabled = true;
  try {
    const f = campo("relatorio").files[0];
    const canal = campo("canal").value;
    const hv = campo("hash-video").value.trim().toLowerCase();
    const hr = campo("hash-relatorio").value.trim().toLowerCase();
    if (!f || f.size < 1 || f.size > 65536 || !hash.test(hr) || !hash.test(hv)) {
      resultado.textContent = "Confira o arquivo e os dois códigos SHA-256.";
      return;
    }
    if (!globalThis.crypto?.subtle) {
      resultado.textContent = "Esta conferência pede HTTPS ou um endereço local seguro.";
      return;
    }
    const bytes = await f.arrayBuffer();
    if (hex(await crypto.subtle.digest("SHA-256", bytes)) !== hr) {
      resultado.textContent = "Retida: o relatório não é a versão esperada.";
      return;
    }
    const r = JSON.parse(new TextDecoder("utf-8", {fatal:true}).decode(bytes));
    if (!r || r.canal !== canal || r.video_sha256 !== hv || typeof r.sha256_vinculo !== "string" || !hash.test(r.sha256_vinculo)
        || r.privacidade !== "private" || r.publicar_permitido !== false || r.alterar_fila_permitido !== false) {
      resultado.textContent = "Retida: os vínculos, o canal ou as permissões não conferem.";
      return;
    }
    if (r.estado !== "CONFERIDO_PARA_REVISAO_PRIVADA" || r.voz !== "pass"
        || !Array.isArray(r.retencoes) || r.retencoes.length !== 0) {
      resultado.textContent = "Retida: o relatório ainda pede revisão. Confira os motivos na sua cópia privada.";
      return;
    }
    resultado.textContent = "Versão conferida. Pode seguir para revisão manual. Nada foi enviado.";
  } catch (_) {
    resultado.textContent = "Retida: não foi possível ler ou conferir o relatório.";
  } finally {
    btn.disabled = false;
  }
});
