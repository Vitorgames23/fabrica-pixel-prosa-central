const CACHE = "fabrica-pixel-prosa-v9";
const SHELL = [
  "./",
  "index.html",
  "style.css",
  "app.js?v=8",
  "painel-status.js",
  "revisao-local.html",
  "revisao-local.js",
  "manifest.json",
  "icons/favicon.png",
  "icons/icon-192.png",
  "icons/icon-512.png",
  "icons/icon-192-maskable.png",
  "icons/icon-512-maskable.png",
  "icons/apple-touch-icon.png",
  "assets/robo_vitor.png",
  "assets/robo_pauta.png",
  "assets/robo_roteiro.png",
  "assets/robo_narracao.png",
  "assets/robo_cenas.png",
  "assets/robo_montagem.png",
  "assets/robo_shorts.png",
  "assets/robo_thumbnail.png",
  "assets/robo_agenda.png",
  "assets/mesa.png",
  "assets/check.png",
  "assets/erro.png",
  "assets/planta.png",
  "assets/cafe.png",
  "assets/rack.png",
  "assets/relogio.png",
  "assets/quadro1.png",
  "assets/quadro2.png",
  "assets/cacto.png",
  "assets/favicon.png",
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE).then((cache) => cache.addAll(SHELL.map((path) => new Request(path, { cache: "reload" })))).then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k.startsWith("fabrica-pixel-prosa-") && k !== CACHE).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  const isData = url.pathname.includes("/data/");
  if (isData) {
    const key = url.origin + url.pathname;
    event.respondWith((async () => {
      const cache = await caches.open(CACHE);
      try {
        const response = await fetch(req);
        if (!response.ok) throw new Error(String(response.status));
        try { await cache.put(key, response.clone()); } catch { /* online sem cache */ }
        return response;
      } catch {
        const saved = await cache.match(key);
        if (!saved) return new Response(null, { status: 503 });
        const headers = new Headers(saved.headers);
        headers.set("X-Pixel-Cache", "1");
        return new Response(saved.body, { status: saved.status, headers });
      }
    })());
    return;
  }

  const isShell = req.mode === "navigate" || /\/app\.js$/.test(url.pathname);
  if (isShell) {
    event.respondWith((async () => {
      const cache = await caches.open(CACHE);
      try {
        const response = await fetch(req, { cache: "no-store" });
        if (!response.ok) throw new Error(String(response.status));
        try { await cache.put(req, response.clone()); } catch { /* online sem cache */ }
        return response;
      } catch {
        return (await cache.match(req)) ||
          (await cache.match(url.pathname.endsWith("/revisao-local.html") ? "revisao-local.html" :
            req.mode === "navigate" ? "index.html" : "app.js?v=8")) ||
          new Response(null, { status: 503 });
      }
    })());
    return;
  }

  event.respondWith(
    caches.match(req).then((cached) => {
      const fetched = fetch(req).then((res) => {
        if (res && res.ok) {
          const copy = res.clone();
          caches.open(CACHE).then((c) => c.put(req, copy));
        }
        return res;
      }).catch(() => cached);
      return cached || fetched;
    })
  );
});
