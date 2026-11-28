/* Bot da IA do Pixel Prosa — joga o t-rex-runner de verdade (lê obstáculos do jogo). */
(function () {
  const t0 = Date.now();
  let attempt = 0;
  let high = 0;
  let started = false;
  let waitingRestart = false;
  let lastSentScore = -1;
  let duckUntil = 0;
  let patched = false;

  function now() { return (Date.now() - t0) / 1000; }

  function log(obj) {
    obj.t = +now().toFixed(3);
    try {
      fetch("/evento", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(obj)
      }).catch(function () {});
    } catch (e) {}
  }

  function patchArcade() {
    if (patched || !window.Runner || !Runner.prototype) return;
    Runner.prototype.setArcadeMode = function () {};
    Runner.prototype.setArcadeModeContainerScale = function () {};
    patched = true;
  }

  function scoreOf(r) {
    if (!r || !r.distanceMeter) return 0;
    return r.distanceMeter.getActualDistance(Math.ceil(r.distanceRan)) || 0;
  }

  function levelOf() {
    // Tentativas vão melhorando, como um treino.
    if (attempt <= 2) {
      return { name: "APRENDIZ", coeff: 0.22, late: 8, duck: false };
    }
    if (attempt <= 4) {
      return { name: "MELHORANDO", coeff: 0.58, late: 16, duck: false };
    }
    if (attempt <= 6) {
      return { name: "LIGADA", coeff: 0.84, late: 4, duck: true };
    }
    return { name: "FOCADA", coeff: 0.97, late: 0, duck: true };
  }

  function hud(r, sc, lv) {
    var el = function (id, v) { var n = document.getElementById(id); if (n) n.textContent = v; };
    el("st-pontos", String(sc).padStart(5, "0"));
    el("st-tentativa", String(attempt || 1));
    el("st-recorde", String(high));
    el("st-nivel", lv.name);
  }

  function startGame(r) {
    patchArcade();
    r.loadSounds && r.loadSounds();
    if (typeof r.playIntro === "function" && !r.activated) {
      r.playIntro();
    } else if (!r.playing) {
      r.playing = true;
      r.activated = true;
      r.paused = false;
      r.update();
    }
    if (r.tRex && !r.tRex.jumping) {
      r.tRex.startJump(r.currentSpeed);
    }
    // garante largura total do canvas (a intro anima até 600px)
    if (r.containerEl) {
      r.containerEl.style.width = (r.dimensions && r.dimensions.WIDTH ? r.dimensions.WIDTH : 600) + "px";
      r.containerEl.style.height = (r.dimensions && r.dimensions.HEIGHT ? r.dimensions.HEIGHT : 150) + "px";
    }
  }

  function think() {
    var r = window.Runner && Runner.instance_;
    if (!r || !r.tRex) return;
    patchArcade();

    if (!started) {
      started = true;
      attempt = 1;
      var lv0 = levelOf();
      log({ event: "start", attempt: attempt, level: lv0.name });
      startGame(r);
      return;
    }

    var lv = levelOf();
    var sc = scoreOf(r);
    if (sc > high) high = sc;
    hud(r, sc, lv);

    if (sc !== lastSentScore && (sc % 50 === 0 || sc - lastSentScore >= 50)) {
      lastSentScore = sc;
      log({ event: "score", attempt: attempt, score: sc, high: high, level: lv.name, speed: +((r.currentSpeed || 0).toFixed(2)) });
    }

    if (r.crashed) {
      if (!waitingRestart) {
        waitingRestart = true;
        if (sc > high) high = sc;
        log({ event: "crash", attempt: attempt, score: sc, high: high, level: lv.name, speed: +((r.currentSpeed || 0).toFixed(2)) });
        setTimeout(function () {
          attempt += 1;
          lastSentScore = -1;
          var lv2 = levelOf();
          log({ event: "restart", attempt: attempt, level: lv2.name, high: high });
          if (typeof r.restart === "function") r.restart();
          if (r.containerEl) {
            r.containerEl.style.width = "600px";
            r.containerEl.style.height = "150px";
          }
          waitingRestart = false;
        }, 1200);
      }
      return;
    }

    if (!r.playing) return;

    var obsArr = r.horizon && r.horizon.obstacles;
    var obs = obsArr && obsArr.length ? obsArr[0] : null;
    var tRex = r.tRex;
    var speed = r.currentSpeed || 6;

    if (tRex.ducking && Date.now() > duckUntil) {
      tRex.setDuck(false);
    }

    if (!obs) return;

    var distance = obs.xPos - tRex.xPos;
    var look = speed * (20 * lv.coeff) + lv.late;
    var typ = obs.typeConfig && obs.typeConfig.type;
    var y = obs.yPos;
    var highPtero = typ === "PTERODACTYL" && y <= 55;

    if (distance < look && distance > -5) {
      if (lv.duck && highPtero) {
        if (!tRex.jumping && !tRex.ducking) {
          tRex.setDuck(true);
          duckUntil = Date.now() + 400;
        }
      } else if (!tRex.jumping && !tRex.ducking) {
        tRex.startJump(speed);
      }
    }
  }

  function loop() {
    try { think(); } catch (e) { console && console.warn && console.warn(e); }
    requestAnimationFrame(loop);
  }

  function boot() {
    patchArcade();
    var tries = 0;
    var iv = setInterval(function () {
      tries++;
      patchArcade();
      if (window.Runner && Runner.instance_ && Runner.instance_.tRex) {
        clearInterval(iv);
        log({ event: "ready" });
        loop();
      } else if (tries > 200) {
        clearInterval(iv);
        log({ event: "error", msg: "Runner não iniciou" });
      }
    }, 50);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot);
  } else {
    boot();
  }
})();
