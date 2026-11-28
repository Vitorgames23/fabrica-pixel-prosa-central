// Pixel Prosa (21/11/2026): igual ao application.js original, mas começa sem estado salvo
// e expõe o jogo em window.gm para o bot (MIT permite modificar; crédito na descrição).
try { window.localStorage.clear(); } catch (e) {}
window.requestAnimationFrame(function () {
  window.gm = new GameManager(4, KeyboardInputManager, HTMLActuator, LocalStorageManager);
});
