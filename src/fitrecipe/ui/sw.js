// Guarda a casca do app, as fotos já vistas e as receitas abertas, para abrir sem internet.
const V = "v6", SHELL = "shell-" + V, DATA = "data-" + V, PICS = "pics-" + V;
const FILES = ["/", "/en", "/app.js", "/account.js", "/text.js", "/style.css", "/sans.woff2", "/icon.svg", "/icon-192.png"];
const LIMIT = {[DATA]: 300, [PICS]: 400};

addEventListener("install", e => e.waitUntil(caches.open(SHELL).then(c => c.addAll(FILES)).then(() => skipWaiting())));
addEventListener("activate", e => e.waitUntil((async () => {
  for (const k of await caches.keys()) if (![SHELL, DATA, PICS].includes(k)) await caches.delete(k);
  await clients.claim();
})()));

async function keep(name, req, res) {
  if (!res.ok) return;
  const c = await caches.open(name);
  await c.put(req, res);
  if (!LIMIT[name]) return;
  const keys = await c.keys();
  for (const k of keys.slice(0, Math.max(0, keys.length - LIMIT[name]))) await c.delete(k);
}
/** Rede primeiro; sem rede, a última cópia guardada. */
async function fresh(e, name, spare) {
  try {
    const r = await fetch(e.request);
    e.waitUntil(keep(name, e.request, r.clone()));
    return r;
  } catch (x) {
    const old = await caches.match(e.request) || (spare && await caches.match(spare));
    if (old) return old;
    throw x;
  }
}
addEventListener("fetch", e => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin || u.pathname.startsWith("/api/docs") || u.pathname === "/api/openapi.json") return;
  if (/^\/(api\/(account|admin)|auth)(\/|$)/.test(u.pathname)) return;  // dados de pessoas não ficam guardados aqui
  if (e.request.mode === "navigate") {  // todas as páginas usam a mesma casca
    e.respondWith(fetch(e.request).catch(() => caches.match(/^\/en(\/|$)/.test(u.pathname) ? "/en" : "/")));
  } else if (u.pathname.startsWith("/photos/")) {
    e.respondWith(caches.match(e.request).then(hit => hit || fetch(e.request).then(r => { e.waitUntil(keep(PICS, e.request, r.clone())); return r; })));
  } else if (u.pathname.startsWith("/api/")) e.respondWith(fresh(e, DATA));
  else if (FILES.includes(u.pathname)) e.respondWith(fresh(e, SHELL));
});
