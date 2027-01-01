import {T} from "/text.js";
import screens from "/account.js";
const $ = (s, r = document) => r.querySelector(s), view = $("#view");
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"})[c]);
const langOf = path => /^\/en(\/|$)/.test(path) ? "en" : "pt";
// Primeira visita na página inicial: quem não usa português vai para o inglês.
const saved = (() => { try { return localStorage.lang; } catch { return "x"; } })();
if (location.pathname === "/" && !saved && !/^pt/i.test(navigator.language)) history.replaceState(null, "", "/en");
let lang = langOf(location.pathname), t = T[lang], stats = {}, turn = 0;
const num = (v, d = 0) => v == null ? "–" : Number(v).toLocaleString(t.locale, {maximumFractionDigits: d});
const safe = u => /^https?:\/\//.test(u || "") ? u : null;
const RANGES = [["kcal_max", "kcal", 100, 1000, 50, "upTo", "kcal"], ["protein_min", "protein", 0, 60, 5, "from", "g"], ["fat_max", "fat", 5, 60, 5, "upTo", "g"], ["carbs_max", "carbs", 5, 120, 5, "upTo", "g"]];

const api = async (url, body) => {
  const r = await fetch(url, body && {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify({...body, lang})});
  if (!r.ok) { const e = await r.json().catch(() => ({})); throw Error(typeof e.detail === "string" ? e.detail : t.oops); }
  return r;
};
const get = async u => (await api(u + (u.includes("?") ? "&" : "?") + "lang=" + lang)).json();
/** Listas guardadas só neste aparelho: receitas salvas e vistas. */
const shelf = {
  all: k => { try { return JSON.parse(localStorage[k] || "[]"); } catch { return []; } },
  put: (k, list) => { try { localStorage[k] = JSON.stringify(list); } catch {} },
  owner: () => { const o = shelf.all("owner"); return typeof o === "string" ? o : ""; },
  has: slug => shelf.all("saved").includes(slug),
};
/** Conta: quem entrou, e os pedidos ligados a ela. Um caminho curto vai para /api/account. */
let me = {user: null, ways: [], mail: false};
const call = async (method, path, body) => {
  const url = path.startsWith("/api/") ? path : "/api/account" + path;
  const r = await fetch(url + (url.includes("?") ? "&" : "?") + "lang=" + lang, {method, ...(body && {headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)})});
  const d = await r.json().catch(() => ({}));
  if (!r.ok) throw Object.assign(Error(typeof d.detail === "string" ? d.detail : t.oops), {status: r.status});
  return d;
};
/** Ao sair, o aparelho não fica com nada da conta. */
async function left() {
  for (const k of ["saved", "seen", "owner", "pending"]) try { localStorage.removeItem(k); } catch {}
  me.user = null;
  if ("caches" in window) for (const k of await caches.keys()) if (k.startsWith("data-")) await caches.delete(k);
}
/** Pergunta quem entrou e iguala as receitas salvas do aparelho às da conta. */
async function refresh() {
  try { me = await call("GET", ""); } catch { return; }  // sem internet, vale o que está no aparelho
  const owner = shelf.owner();
  if (!me.user) { if (owner) await left(); return; }
  try {
    if (owner && owner !== me.user.id) { const u = me.user; await left(); me.user = u; }
    const late = shelf.owner() ? shelf.all("pending") : shelf.all("saved").map(s => [s, 1]).reverse();
    for (const [s, on] of late) if (!on) await call("DELETE", "/saved/" + encodeURIComponent(s));
    const add = late.filter(x => x[1]).map(x => x[0]);
    const d = await (add.length ? call("POST", "/saved", {slugs: add}) : call("GET", "/saved"));
    shelf.put("saved", d.slugs); shelf.put("pending", []); shelf.put("owner", me.user.id);
  } catch {}
}
const href = (kind, rest = "") => t.paths[kind] + rest;

async function events(url, body, on) {
  const reader = (await api(url, body)).body.pipeThrough(new TextDecoderStream()).getReader();
  for (let buf = ""; ;) {
    const {done, value} = await reader.read();
    if (done) break;
    const parts = (buf += value).split("\n\n");
    buf = parts.pop();
    for (const p of parts) if (p.startsWith("data: ")) on(JSON.parse(p.slice(6)));
  }
}

function mix(r) {
  const k = [r.protein * 4, r.carbs * 4, r.fat * 9], all = k.reduce((a, b) => a + b, 0) || 1;
  return `<div><div class="mix" aria-hidden="true">${k.map(x => `<i style="width:${x / all * 100}%"></i>`).join("")}</div>
  <div class="key"><b>${num(r.protein)} ${t.gp}</b><span>${num(r.carbs)} ${t.gc}</span><span>${num(r.fat)} ${t.gf}</span></div></div>`;
}
const serves = n => `${num(n, 1)} ${n > 1 ? t.servings : t.serving}`;
const HEART = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20.5C5.5 16 2.5 12.4 2.5 8.8 2.5 6 4.600 4 7.200 4c1.900 0 3.700 1 4.800 2.900C13.100 5 14.900 4 16.800 4c2.600 0 4.700 2 4.700 4.800 0 3.600-3 7.200-9.500 11.700z"/></svg>`;
const heart = r => `<button type="button" class="heart" data-save="${esc(r.slug)}" aria-pressed="${shelf.has(r.slug)}" aria-label="${esc(t.saveIt(r.title))}">${HEART}</button>`;
const card = (r, i) => `<div class="cell"><a class="card" data-go href="${href("recipe", r.slug)}">${r.photo ? `<div class="pic"><img src="${esc(r.photo.src)}" alt="" loading="lazy" decoding="async" width="480" height="360">${r.photo.exact ? "" : `<span>${t.illus}</span>`}</div>` : ""}
  <h3>${i ? `[${i}] ` : ""}${esc(r.title)}</h3><small>${[serves(r.servings), r.minutes && num(r.minutes) + " min", r.cuisine].filter(Boolean).map(esc).join(", ")}</small>
  ${(r.rich || []).map(x => `<div class="rich">${esc(x.label)}: <b>${num(x.share * 100)}%</b> ${t.dv}</div>`).join("")}
  <div class="nums"><b>${num(r.kcal)}</b><span>${t.perServing}</span></div>${mix(r)}</a>${heart(r)}</div>`;
const fill = (el, list) => { el.innerHTML = list; for (const i of el.querySelectorAll("img")) i.onerror = () => i.closest(".pic,.lead")?.remove(); };

function filters(p) {
  const on = (name, id) => p.getAll(name).includes(id);
  const box = (name, x) => `<label><input type="checkbox" name="${name}" value="${x.id}" ${on(name, x.id) ? "checked" : ""}><span>${esc(x.label)}</span></label>`;
  const pick = (name, list) => `<div class="pick">${list.filter(x => x.count || on(name, x.id)).map(x => box(name, x)).join("")}</div>`;
  const by = ids => ids.map(i => stats[lang].tags.find(x => x.id === i)), s = stats[lang];
  return `<aside class="filters" id="filters">
  <fieldset><legend>${t.fProtein}</legend>${pick("protein", s.proteins)}</fieldset>
  <fieldset><legend>${t.fServing}</legend>${RANGES.map(([k, l, lo, hi, st, w, u]) => {
    const off = k === "protein_min" ? lo : hi, v = p.get(k) ?? off;
    return `<label class="lab" for="${k}">${t[l]}<output id="o-${k}">${+v === off ? t.any : `${t[w]} ${esc(v)} ${u}`}</output></label>
    <input type="range" id="${k}" data-off="${off}" data-w="${t[w]}" data-u="${u}" min="${lo}" max="${hi}" step="${st}" value="${esc(v)}" aria-valuetext="${+v === off ? t.any : `${t[w]} ${esc(v)} ${u}`}">`; }).join("")}</fieldset>
  <fieldset><legend>${t.fRich}</legend>${s.nutrients.map(g => `<details class="cz" ${g.items.some(x => on("tag", x.id)) ? "open" : ""}><summary>${esc(g.label)}</summary>${pick("tag", g.items)}</details>`).join("")}</fieldset>
  <fieldset><legend>${t.fGoal}</legend>${pick("tag", by(["snack-proteico", "alta-proteina", "low-carb", "pouca-gordura", "baixo-indice-glicemico", "baixa-carga-glicemica", "leve", "pre-treino", "pos-treino", "rapida", "passo-a-passo"]))}</fieldset>
  <fieldset><legend>${t.fDiet}</legend>${pick("tag", by(["vegetariana", "vegana", "sem-gluten", "sem-lactose", "sem-acucar", "sem-porco-alcool"]))}</fieldset>
  <fieldset><legend>${t.fCourse}</legend>${pick("tag", s.categories)}</fieldset>
  <fieldset><legend>${t.fCuisine}</legend>${s.regions.filter(g => g.count).map(g => `<details class="cz" ${[g, ...g.cuisines].some(c => on("cuisine", c.id)) ? "open" : ""}><summary>${esc(g.label)}</summary>
    <div class="pick">${box("cuisine", {id: g.id, label: t.all})}${g.cuisines.map(c => box("cuisine", c)).join("")}</div></details>`).join("")}</fieldset></aside>`;
}

async function list(p, mine) {
  $("#q").value = p.get("q") || "";
  document.title = `${p.get("q") || t.recipeN} | FitRecipe`;
  const was = document.activeElement?.closest("#filters,.tools") && document.activeElement, old = $("#filters")?.classList.contains("open"), closed = [...document.querySelectorAll("details.cz")].map(d => d.open);
  view.innerHTML = `<div class="wrap find">${filters(p)}<section><div class="bar"><h1 id="n">${t.searching}</h1>
  <div class="tools"><button type="button" class="btn alt toggle" id="tg" aria-controls="filters" aria-expanded="${!!old}">${t.filters}</button>${countries("country", t.countryAll, p.getAll("cuisine"))}${nutrients(p.getAll("tag"))}<label class="vh" for="sort">${t.sortBy}</label><select id="sort">${Object.entries(t.sorts).map(([k, v]) => `<option value="${k}">${v}</option>`).join("")}</select></div></div>
  <div class="said" id="said"></div>${foods(p.getAll("tag"))}<h2 class="vh">${t.results}</h2><div class="grid" id="grid"></div><button class="btn alt more" id="more" hidden>${t.more}</button></section></div>`;
  if (old) $("#filters").classList.add("open");
  document.querySelectorAll("details.cz").forEach((d, i) => { if (closed[i]) d.open = true; });
  $("#sort").value = p.get("sort") || "";
  // A tela é refeita a cada filtro: o foco volta para onde a pessoa estava, senão o teclado recomeça do topo.
  if (was) (was.id ? $("#" + was.id) : $(`#filters [name="${was.name}"][value="${was.value}"]`))?.focus({preventScroll: true});
  const redo = () => {
    const n = new URLSearchParams();
    if (p.get("q")) n.set("q", p.get("q"));
    for (const c of document.querySelectorAll("#filters :checked")) if (c.name && !n.getAll(c.name).includes(c.value)) n.append(c.name, c.value);
    for (const r of document.querySelectorAll("#filters [type=range]")) if (r.value !== r.dataset.off) n.set(r.id, r.value);
    if ($("#sort").value) n.set("sort", $("#sort").value);
    go(href("search", "?" + n), true);
  };
  $("#filters").oninput = e => { const d = e.target.dataset; if (d.off) e.target.setAttribute("aria-valuetext", $("#o-" + e.target.id).textContent = e.target.value === d.off ? t.any : `${d.w} ${e.target.value} ${d.u}`); };
  $("#country").onchange = e => {  // trocar de país substitui a escolha de cozinhas; o muçulmano repete países, daí marcar só a primeira caixa
    for (const c of document.querySelectorAll("#filters [name=cuisine]")) c.checked = false;
    const box = e.target.value && document.querySelector(`#filters [name=cuisine][value="${e.target.value}"]`);
    if (box) box.checked = true;
    redo();
  };
  $("#filters").onchange = e => {  // um país aparece em mais de uma região: as caixas andam juntas
    for (const c of document.querySelectorAll("#filters [name=cuisine]")) if (e.target.name === "cuisine" && c.value === e.target.value) c.checked = e.target.checked;
    redo();
  };
  $("#rich").onchange = e => {
    for (const c of document.querySelectorAll("#filters [name=tag]")) if (c.value.startsWith("rica-em-")) c.checked = c.value === e.target.value;
    redo();
  };
  $("#sort").onchange = redo;
  $("#tg").onclick = () => $("#tg").setAttribute("aria-expanded", $("#filters").classList.toggle("open"));
  let page = 0, seen = 0;
  const load = async () => {
    const q = new URLSearchParams(p); q.set("page", ++page);
    const d = await get("/api/search?" + q);
    if (mine !== turn) return;
    seen += d.results.length;
    $("#n").textContent = d.total ? `${num(d.total)} ${d.total > 1 ? t.recipeN : t.recipe1}` : t.none;
    if (page === 1) $("#tell").textContent = $("#n").textContent;
    $("#said").innerHTML = d.understood.map(x => `<span>${esc(x)}</span>`).join("") + (d.relaxed ? `<span>${t.relaxed}</span>` : "");
    if (!d.total) { $("#grid").outerHTML = `<p class="empty">${t.emptyTip}</p>`; $("#more").hidden = true; return; }
    const part = document.createElement("div"); part.style.display = "contents";
    fill(part, d.results.map(r => card(r)).join("")); $("#grid").append(part);
    $("#more").hidden = seen >= d.total;
  };
  $("#more").onclick = load;
  await load();
}

/** Lista de países para o filtro: um <select> com o nome do país no idioma da página e o total de receitas. */
function countries(id, first, picked = []) {
  const names = new Intl.DisplayNames(t.locale, {type: "region"});
  const all = new Map(stats[lang].regions.flatMap(g => g.cuisines).filter(c => c.count).map(c => [c.id, c.count]));
  const list = [...all].map(([c, n]) => [c, names.of(c.slice(2).toUpperCase()), n]).sort((a, b) => a[1].localeCompare(b[1], t.locale));
  const many = picked.length > 1 || picked.some(c => !all.has(c));
  return `<select id="${id}" aria-label="${t.country}"><option value="">${first}</option>${many ? `<option value="*" selected>${t.countryMany}</option>` : ""}${list.map(([c, name, n]) =>
    `<option value="${c}" ${!many && picked[0] === c ? "selected" : ""}>${esc(name)} (${num(n)})</option>`).join("")}</select>`;
}

const rich = () => stats[lang].nutrients.flatMap(g => g.items);
function nutrients(tags) {
  const on = rich().filter(x => tags.includes(x.id));
  return `<select id="rich" aria-label="${t.fRich}"><option value="">${t.richPick}</option>${on.length > 1 ? `<option value="*" selected>${esc(on.map(x => x.label).join(", "))}</option>` : ""}${stats[lang].nutrients.map(g =>
    `<optgroup label="${esc(g.label)}">${g.items.map(x => `<option value="${x.id}" ${on.length === 1 && on[0] === x ? "selected" : ""}>${esc(x.label)} (${num(x.count)})</option>`).join("")}</optgroup>`).join("")}</select>`;
}
const foods = tags => rich().filter(x => tags.includes(x.id)).map(x => `<p class="note tip">${esc(t.richFoods(x.label, x.foods.join(", ")))}</p>`).join("");
const country = c => new Intl.DisplayNames(t.locale, {type: "region"}).of(c.slice(2).toUpperCase());
const mosaic = list => `<nav class="mosaic" aria-label="${t.world}">${list.map(c => `<a data-go href="${href("search", "?cuisine=" + c.id)}"><img src="${esc(c.photo)}" alt="" decoding="async" width="360" height="270"><span><b>${esc(country(c.id))}</b>${esc(c.dish)}</span></a>`).join("")}</nav>`;
const row = (id, title, query) => `<section class="row" id="${id}" hidden><div class="bar"><h2>${title}</h2><div class="tools">${query ? `<a data-go href="${href("search", "?" + query)}">${t.all}</a>` : ""}<button type="button" class="arrow" data-by="-1" aria-label="${t.back}">‹</button><button type="button" class="arrow" data-by="1" aria-label="${t.next}">›</button></div></div><div class="rail"></div></section>`;
/** Um prato por foto: fileira com fotos repetidas cansa. */
const mixed = list => list.filter((r, i) => r.photo && list.findIndex(x => x.photo?.src === r.photo.src) === i);
const into = (id, d) => { const el = $("#" + id); if (el && d.results.length) { fill($(".rail", el), (id === "seen" ? d.results : mixed(d.results)).slice(0, 12).map(r => card(r)).join("")); el.hidden = false; } };

async function home(p, mine) {
  $("#q").value = ""; document.title = `FitRecipe: ${t.hero}`;
  const s = stats[lang], places = new Set(s.regions.flatMap(g => g.cuisines).map(c => c.id)).size, seen = shelf.all("seen");
  const rows = [["lean", "protein_min=30&fat_max=12&tag=passo-a-passo"], ["sweets", "tag=k-dessert&protein_min=10&tag=passo-a-passo"], ["snacks", "tag=snack-proteico"], ["drinks", "tag=k-drink&kcal_max=300&tag=passo-a-passo"]];
  view.innerHTML = `<section class="hero"><h1>${t.hero}</h1><p>${t.heroText(num(s.total), places)}</p></section>
  <div class="wrap first">${mosaic(s.world)}<p class="center"><a class="btn alt" data-go href="${t.paths.world}">${t.worldAll}</a></p>
  ${row("seen", t.recent)}${rows.map(([k, q]) => row(k, t[k], q)).join("")}
  <h2>${t.byNutrient}</h2><nav class="nutri" aria-label="${t.byNutrient}">${rich().filter(x => x.count).slice().sort((a, b) => ORDER.indexOf(b.id) - ORDER.indexOf(a.id)).slice(0, 12).map(x =>
    `<a data-go href="${href("search", "?tag=" + x.id)}"><b>${esc(x.label)}</b><small>${esc(x.foods.slice(0, 3).join(", "))}</small></a>`).join("")}</nav></div>`;
  const ask = (id, url) => get(url).then(d => mine === turn && into(id, d));
  await Promise.all([...rows.map(([k, q]) => ask(k, `/api/search?${q}&size=48`)), ...(seen.length ? [ask("seen", cards(seen))] : [])].map(x => x.catch(() => {})));
}
const ORDER = ["rica-em-fibras", "rica-em-folato", "rica-em-vitamina-e", "rica-em-vitamina-a", "rica-em-selenio", "rica-em-potassio", "rica-em-magnesio", "rica-em-zinco", "rica-em-vitamina-c", "rica-em-vitamina-d", "rica-em-b12", "rica-em-calcio", "rica-em-ferro"];
const cards = list => "/api/cards?" + list.map(s => "slug=" + encodeURIComponent(s)).join("&");

function worldPage() {
  document.title = `${t.world} | FitRecipe`;
  const s = stats[lang], link = (c, name) => `<a data-go href="${href("search", "?cuisine=" + c.id)}">${esc(name)} <small>${num(c.count)}</small></a>`;
  view.innerHTML = `<div class="wrap"><div class="bar"><h1>${t.world}</h1>${countries("where", t.countryPick)}</div>${mosaic(s.world)}
  ${s.regions.filter(g => g.count).map(g => `<section class="region"><h2>${esc(g.label)}</h2><nav class="world" aria-label="${esc(g.label)}">${link(g, t.all)}${g.cuisines.map(c => link(c, country(c.id))).join("")}</nav></section>`).join("")}</div>`;
  $("#where").onchange = e => e.target.value && go(href("search", "?cuisine=" + e.target.value));
}

async function savedPage(mine) {
  document.title = `${t.savedTitle} | FitRecipe`;
  const list = shelf.all("saved"), d = list.length ? await get(cards(list)) : {results: []};
  if (mine !== turn) return;
  fill(view, `<div class="wrap"><h1>${t.savedTitle}</h1><p class="meta">${d.results.length ? (me.user ? t.savedSync : t.savedText) : t.savedNone}${me.user ? "" : ` <a data-go href="${t.paths.login}?${new URLSearchParams({next: t.paths.saved})}">${t.savedEnter}</a>`}</p><h2 class="vh">${t.results}</h2><div class="grid">${d.results.map(r => card(r)).join("")}</div>
  ${matchMedia("(display-mode: standalone)").matches ? "" : `<section class="panel"><h2>${t.installTitle}</h2><p>${t.installText}</p></section>`}</div>`);
}

/** Acessibilidade: tamanho, contraste e movimento. Fica só neste aparelho. */
const ease = {...(() => { try { return JSON.parse(localStorage.ease || "{}"); } catch { return {}; } })()};
function applyEase() {
  const d = document.documentElement.dataset, more = ease.contrast ?? (matchMedia("(prefers-contrast: more)").matches ? "high" : "");
  d.size = ease.size || ""; d.contrast = more; d.still = ease.still || "";
}
applyEase();
function easePage() {
  const x = t.ease;
  document.title = `${x.title} | FitRecipe`;
  const now = {size: ease.size || "", contrast: document.documentElement.dataset.contrast, still: ease.still || ""};
  view.innerHTML = `<div class="wrap ease"><h1>${x.title}</h1><p class="meta">${x.text}</p><form id="es">${Object.entries(x.groups).map(([k, g]) =>
    `<fieldset><legend>${g.name}</legend><div class="pick">${Object.entries(g.choices).map(([v, label]) => `<label><input type="radio" name="${k}" value="${v === "normal" ? "" : v}" ${now[k] === (v === "normal" ? "" : v) ? "checked" : ""}><span>${label}</span></label>`).join("")}</div></fieldset>`).join("")}</form>
    <h2>${x.keys}</h2><ul>${x.keyList.map(i => `<li>${i}</li>`).join("")}</ul></div>`;
  $("#es").onchange = e => { ease[e.target.name] = e.target.value; try { localStorage.ease = JSON.stringify(ease); } catch {} applyEase(); $("#tell").textContent = x.done; };
}

function aiPage() {
  document.title = `${t.nav.ai} | FitRecipe`;
  view.innerHTML = `<div class="wrap ai"><h1>${t.aiTitle}</h1><p class="meta">${t.aiText}</p><form id="af"><label class="vh" for="aq">${t.aiTitle}</label><textarea id="aq" rows="3" maxlength="500" placeholder="${esc(t.aiHint)}"></textarea><button>${t.aiGo}</button></form>
  <nav class="tries" aria-label="${t.examples}">${t.tries.map(x => `<a data-go href="${href("search", "?" + new URLSearchParams({ia: x}))}">${x}</a>`).join("")}</nav></div>`;
  const send = e => { e?.preventDefault(); const q = $("#aq").value.trim(); q.length < 3 ? $("#aq").focus() : go(href("search", "?" + new URLSearchParams({ia: q}))); };
  $("#af").onsubmit = send;
  $("#aq").onkeydown = e => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) send(e); };
}

/** Escreve a resposta conforme ela chega. Devolve o que tratar em cada evento. */
function typing(el, scroll = () => {}) {
  let text = "";
  const live = el.closest("[aria-live]");  // leitores de tela esperam a resposta acabar, em vez de ler cada pedaço
  live?.setAttribute("aria-busy", "true");
  const set = v => { text = v; el.classList.remove("step"); el.textContent = text; scroll(); };
  return {done: () => live?.setAttribute("aria-busy", "false"), step: s => { if (!text) el.textContent = t.steps[s] || "…"; }, add: v => set(text + v), set, get text() { return text; }};
}

async function ask(question, mine) {
  $("#q").value = question; document.title = `${question} | FitRecipe`;
  view.innerHTML = `<div class="wrap"><div class="say"><h1 style="font-size:24px">${esc(question)}</h1><p id="text" class="step" aria-live="polite">${t.looking}</p></div>
  <div class="said" id="said"></div><h2 class="vh">${t.results}</h2><div class="grid" id="grid"></div></div>`;
  const out = typing($("#text"));
  try {
    await events("/api/ask", {question}, e => {
      if (mine !== turn) return;
      if (e.step) out.step(e.step);
      if (e.found) { $("#said").innerHTML = e.found.understood.map(x => `<span>${esc(x)}</span>`).join(""); fill($("#grid"), e.found.results.map((r, i) => card(r, i + 1)).join("")); }
      if (e.text) out.add(e.text);
      if (e.replace || e.error) out.set(e.replace || e.error);
      if (e.result && out.text.trim() !== e.result.answer) out.set(e.result.answer);
    });
  } catch (e) { if (mine === turn) out.set(e.message); }
  out.done();
}

async function recipe(slug, mine) {
  const r = await get("/api/recipes/" + encodeURIComponent(slug));
  if (mine !== turn) return;
  const s = stats[lang], label = Object.fromEntries([...s.tags, ...s.proteins].map(x => [x.id, x.label])), link = safe(r.url), ph = r.photo;
  shelf.put("seen", [slug, ...shelf.all("seen").filter(x => x !== slug)].slice(0, 12));
  let eat = 1, chat = [];
  const rows = [["kcal", "kcal"], ["protein", "g"], ["carbs", "g"], ["fat", "g"], ["fiber", "g"], ["sugar", "g"], ["satfat", "g"], ["sodium", "mg"]].filter(x => r[x[0]] != null);
  const level = (v, lo, hi, f) => t[(v <= lo ? "low" : v < hi ? "mid" : "high") + f];
  const micro = (r.micro || []).filter(x => x.share >= .01).sort((a, b) => b.share - a.share), digits = v => v < 10 ? 1 : 0;
  const line = x => `<li class="${x.rich ? "hit" : ""}"><span>${esc(x.label)}</span><span>${num(x.amount, digits(x.amount))} ${x.unit}</span><b>${num(x.share * 100)}%</b><i aria-hidden="true"><i style="width:${Math.min(100, x.share * 100)}%"></i></i></li>`;
  document.title = `${r.title} | FitRecipe`;
  const meta = [`${t.serves(num(r.servings, 1), r.servings <= 1)} (${serves(r.servings)})`, r.minutes && `${num(r.minutes)} min`, r.cuisine && t.cuisineOf(r.cuisine)].filter(Boolean).join(", ");
  fill(view, `<div class="wrap rec"><article>
  ${ph ? `<figure class="lead"><img src="${esc(ph.src)}" alt="${esc(ph.dish)}" width="960" height="720"><figcaption>${ph.exact ? "" : esc(t.photoIllus(ph.dish)) + " "}${t.photo}: ${safe(ph.page) ? `<a href="${esc(ph.page)}" rel="noopener" target="_blank">${esc(ph.author)}</a>` : esc(ph.author)}, ${safe(ph.license_url) ? `<a href="${esc(ph.license_url)}" rel="noopener license" target="_blank">${esc(ph.license)}</a>` : esc(ph.license)}</figcaption></figure>` : ""}
  <h1>${esc(r.title)}</h1><p class="meta">${esc(meta)}</p>
  <div class="said" style="margin-top:14px">${[...r.proteins, ...r.tags.filter(x => !x.startsWith("rica-em-"))].map(x => `<span>${esc(label[x] || "")}</span>`).join("")}</div>
  <div class="acts"><button type="button" class="btn" data-save="${esc(r.slug)}" aria-pressed="${shelf.has(r.slug)}">${HEART}<span>${shelf.has(r.slug) ? t.unsave : t.save}</span></button><a class="btn alt toask" href="#chat">${t.askIt}</a><button type="button" class="btn alt" id="share">${t.share}</button></div>
  <section class="panel" aria-label="${t.nutrition}"><div class="big"><div><b>${num(r.kcal)}</b><span>${t.perServing}</span></div>${[["p", "protein"], ["c", "carbs"], ["f", "fat"]].map(([c, k]) => `<div class="${c}"><b>${num(r[k])} g</b><span>${t[k].toLowerCase()}</span></div>`).join("")}</div>
  <div class="eat"><span>${t.eating}</span><button id="less" aria-label="${t.less}">−</button><b id="eat"></b><button id="plus" aria-label="${t.plus}">+</button></div>
  <table><thead><tr><th><span class="vh">${t.nutrition}</span></th><th>${t.serving[0].toUpperCase() + t.serving.slice(1)}</th><th>${t.you}</th><th>${t.total}</th></tr></thead><tbody>${rows.map(([k, u]) =>
    `<tr><td>${t[k]}</td><td>${num(r[k])} ${u}</td><td data-k="${k}" data-u="${u}"></td><td>${num(r[k] * r.servings)} ${u}</td></tr>`).join("")}</tbody></table>
  ${r.gi == null && r.gl == null ? "" : `<dl class="gly">${r.gi == null ? "" : `<div><dt>${t.gi}</dt><dd><b>${num(r.gi)}</b> ${level(r.gi, 55, 70, "")}</dd></div>`}${r.gl == null ? "" : `<div><dt>${t.gl}</dt><dd><b>${num(r.gl)}</b> ${level(r.gl, 10, 20, "F")}</dd></div>`}</dl>`}
  <p class="note">${r.nutrition_from === "source" ? t.fromSource(micro.length > 0) : t.fromTable}${r.gl == null ? "" : " " + t.glNote}</p></section>
  ${micro.length ? `<section class="micro"><h2>${t.micro}</h2><p class="note">${t.microText}</p><ul>${micro.slice(0, 6).map(line).join("")}</ul>${micro.length > 6 ? `<details><summary>${t.microMore}</summary><ul>${micro.slice(6).map(line).join("")}</ul></details>` : ""}</section>` : ""}
  <h2>${t.ingredients}</h2>${r.partial ? `<p class="note" style="margin:0 0 12px">${t.partial}</p>` : ""}<ul class="ing">${r.ingredients.map(i => `<li>${esc(i)}</li>`).join("")}</ul>
  <h2>${t.method}</h2>${r.steps.length ? `<ol>${r.steps.map(x => `<li>${esc(x)}</li>`).join("")}</ol>` : `<p>${t.noMethod}</p>${link ? `<a class="btn" href="${esc(link)}" rel="noopener" target="_blank">${t.seeMethod}</a>` : ""}`}
  <section class="from"><h2>${t.source}</h2>${link ? `<p>${esc(t.sourceText(r.source, r.author && r.author !== "Wikibooks" ? r.author : ""))} <a href="${esc(link)}" rel="noopener" target="_blank">${t.seeSource}</a></p><p class="note">${t.license}: ${esc(r.license)}. ${r.translated ? t.auto : ""}</p>` : `<p>${t.sourceOwn} ${r.translated ? t.auto : ""}</p>`}</section>
  <h2>${t.similar}</h2><div class="grid">${r.similar.map(x => card(x)).join("")}</div></article>
  <section class="chat" id="chat" aria-label="${t.chatTitle}"><h2>${t.chatTitle}</h2><div class="log" id="log" aria-live="polite"><div class="tries" id="tries">${t.chatTries.map(x => `<button type="button">${x}</button>`).join("")}</div></div>
  <form id="cf"><label class="vh" for="cq">${t.yourQ}</label><input id="cq" maxlength="500" autocomplete="off" placeholder="${t.chatHint}"><button>${t.send}</button></form></section></div>`);
  $("#share").onclick = async () => {
    try { if (navigator.share) await navigator.share({title: r.title, url: location.href}); else { await navigator.clipboard.writeText(location.href); toast(t.copied); } } catch {}
  };
  const portion = () => {
    $("#eat").textContent = serves(eat);
    for (const c of document.querySelectorAll("[data-k]")) c.textContent = `${num(r[c.dataset.k] * eat)} ${c.dataset.u}`;
  };
  $("#less").onclick = () => { eat = Math.max(.5, eat - .5); portion(); };
  $("#plus").onclick = () => { eat = Math.min(20, eat + .5); portion(); };
  const log = $("#log"), down = () => { log.scrollTop = log.scrollHeight; };
  const say = (text, me) => { const p = document.createElement("p"); p.className = "msg" + (me ? " me" : ""); p.textContent = text; log.append(p); down(); return p; };
  let busy = false;
  const send = async question => {
    if (busy || question.trim().length < 2) return;
    busy = true; $("#tries")?.remove(); $("#cq").value = ""; say(question, true);
    const p = say(t.steps.writer); p.classList.add("step");
    const out = typing(p, down);
    try {
      await events(`/api/recipes/${encodeURIComponent(slug)}/chat`, {question, history: chat.slice(-8)}, e => {
        if (mine !== turn) return;
        if (e.step) out.step(e.step);
        if (e.text) out.add(e.text);
        if (e.replace || e.error) out.set(e.replace || e.error);
        if (e.result && !e.result.abstained) { out.set(e.result.answer); chat.push({role: "user", content: question}, {role: "assistant", content: e.result.answer.slice(0, 4000)}); }
      });
    } catch (x) { if (mine === turn) out.set(x.message); }
    out.done();
    busy = false;
  };
  $("#cf").onsubmit = e => { e.preventDefault(); send($("#cq").value); };
  $("#tries").onclick = e => { if (e.target.tagName === "BUTTON") send(e.target.textContent); };
  portion();
}

/** Que tela é este endereço. */
const where = path => ["recipe", "search", "world", "saved", "ai", "login", "account", "admin", "ease"].find(k => path.startsWith(t.paths[k])) || "home";
/** O mesmo endereço no outro idioma. */
function twin(u) {
  const o = T[lang === "en" ? "pt" : "en"].paths, kind = where(u.pathname);
  return o[kind] + (kind === "recipe" ? u.pathname.slice(t.paths.recipe.length) : "") + u.search;
}

const ICONS = {home: '<path d="M4 11 12 4l8 7v9h-5.5v-6h-5v6H4z"/>', search: '<circle cx="11" cy="11" r="7"/><path d="m16.5 16.5 4.5 4.5"/>', world: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3.5 3.5 3.5 14.5 0 18M12 3c-3.5 3.5-3.5 14.5 0 18"/>',
  ai: '<path d="M4 5h16v11h-8l-5 4v-4H4z"/><path d="M8.5 10.5h7"/>', saved: '<path d="M12 20.5C5.5 16 2.5 12.400 2.5 8.800 2.5 6 4.600 4 7.200 4c1.900 0 3.700 1 4.800 2.900C13.100 5 14.900 4 16.800 4c2.600 0 4.700 2 4.700 4.800 0 3.600-3 7.200-9.5 11.700z"/>'};
function frame(u) {
  lang = langOf(u.pathname); t = T[lang];
  document.documentElement.lang = t.locale;
  for (const el of document.querySelectorAll("[data-t]")) el.textContent = t[el.dataset.t];
  $("#q").placeholder = t.hint;
  const now = u.searchParams.get("ia") ? "ai" : where(u.pathname);
  $("#nav").setAttribute("aria-label", "FitRecipe");
  $("#nav").innerHTML = `<a class="brand" data-go href="${t.paths.home}"><img src="/icon.svg" alt="" width="36" height="36"><span>FitRecipe</span></a>` + Object.entries(t.nav).map(([k, v]) =>
    `<a data-go href="${t.paths[k]}" ${k === now ? 'aria-current="page"' : ""}><svg viewBox="0 0 24 24" aria-hidden="true">${ICONS[k]}</svg><span>${v}</span></a>`).join("");
  const from = where(u.pathname) === "login" ? "" : "?" + new URLSearchParams({next: u.pathname + u.search});
  const first = [...(me.user?.name || "")][0];
  $("#me").href = me.user ? t.paths.account : t.paths.login + from;
  $("#me").innerHTML = `<i aria-hidden="true">${first ? esc(first.toUpperCase()) : '<svg viewBox="0 0 24 24"><circle cx="12" cy="8" r="4"/><path d="M4 21c0-4.500 3.500-7 8-7s8 2.500 8 7"/></svg>'}</i><span>${me.user ? t.acc.mine : t.acc.enter}</span>`;
  Object.assign($("#lang"), {href: twin(u), textContent: t.other, lang: lang === "en" ? "pt-BR" : "en"});
}

const people = screens({$, esc, view, go, toast, call, left, refresh, get t() { return t; }, get lang() { return lang; }, get turn() { return turn; }, get me() { return me; }});
const known = refresh();
async function show() {
  const mine = ++turn, u = new URL(location);
  frame(u);
  const now = where(u.pathname), wait = ["saved", "login", "account", "admin"].includes(now);
  if (wait) await known; else if (!me.ways.length) known.then(() => mine === turn && marks(u));
  if (mine !== turn) return;
  if (wait) frame(u);
  try {
    if (!stats[lang]) {
      stats[lang] = await get("/api/stats");
      if (mine !== turn) return;
    }
    $("#credits").innerHTML = `<p>${stats[lang].sources.map(s => `${esc(s.source)}: ${num(s.count)}`).join(". ")}.</p><p>${t.credits}</p><p><a data-go href="${t.paths.ease}">${t.ease.title}</a></p>`;
    const at = where(u.pathname);
    if (at === "world") worldPage();
    else if (at === "saved") await savedPage(mine);
    else if (at === "ai") aiPage();
    else if (at === "ease") easePage();
    else if (at === "login") people.login(u.searchParams);
    else if (at === "account") await people.account(u.searchParams);
    else if (at === "admin") await people.admin(u.searchParams, mine);
    else if (u.pathname.startsWith(t.paths.recipe)) await recipe(decodeURIComponent(u.pathname.slice(t.paths.recipe.length)), mine);
    else if (u.pathname === t.paths.search && u.searchParams.get("ia")) await ask(u.searchParams.get("ia"), mine);
    else if (u.pathname === t.paths.search) await list(u.searchParams, mine);
    else await home(u.searchParams, mine);
  } catch (e) { if (mine === turn) view.innerHTML = `<div class="wrap"><p class="empty">${esc(navigator.onLine ? e.message : t.offline)}</p></div>`; }
}
/** A conta respondeu depois da página: acerta o topo e os corações. */
function marks(u) {
  frame(u);
  for (const b of document.querySelectorAll("[data-save]")) { const on = shelf.has(b.dataset.save), s = $("span", b); b.setAttribute("aria-pressed", on); if (s) s.textContent = on ? t.unsave : t.save; }
}
function go(url, stay) { history.pushState(null, "", url); show(); if (!stay) { scrollTo(0, 0); view.focus({preventScroll: true}); } }
addEventListener("popstate", () => { if (!location.hash) show(); });
function toast(text) { const el = $("#toast"); el.textContent = text; el.classList.add("on"); clearTimeout(toast.t); toast.t = setTimeout(() => el.classList.remove("on"), 2200); }
/** Salva ou tira da lista. Ao salvar, baixa a receita para ela abrir sem internet. */
function save(slug) {
  const was = shelf.has(slug), list = [slug, ...shelf.all("saved").filter(x => x !== slug)].slice(was ? 1 : 0, 200);
  shelf.put("saved", list);
  for (const b of document.querySelectorAll("[data-save]")) if (b.dataset.save === slug) { b.setAttribute("aria-pressed", !was); const s = $("span", b); if (s) s.textContent = was ? t.save : t.unsave; }
  toast(was ? t.savedOff : me.user ? t.savedAcc : t.savedOk);
  if (shelf.owner()) (was ? call("DELETE", "/saved/" + encodeURIComponent(slug)) : call("POST", "/saved", {slugs: [slug]})).catch(() =>
    shelf.put("pending", [...shelf.all("pending").filter(x => x[0] !== slug), [slug, was ? 0 : 1]]));  // sem internet, vai na próxima visita
  if (!was) get("/api/recipes/" + encodeURIComponent(slug)).catch(() => {});
  if (list.length) get(cards(list)).catch(() => {});
}
addEventListener("click", e => {
  if (e.target.closest("#skip")) { e.preventDefault(); view.focus(); return view.scrollIntoView(); }
  const b = e.target.closest("[data-save],[data-by]");
  if (b?.dataset.save) return save(b.dataset.save);
  if (b) { const el = $(".rail", b.closest(".row")); return el.scrollBy({left: b.dataset.by * el.clientWidth * .9, behavior: "smooth"}); }
  const a = e.target.closest("a[data-go],#lang");
  if (!a || e.metaKey || e.ctrlKey || e.shiftKey) return;
  e.preventDefault();
  if (a.id === "lang") try { localStorage.lang = lang === "en" ? "pt" : "en"; } catch {}
  go(a.href);
});
$("#form").onsubmit = e => {  // o país escolhido continua valendo na próxima busca
  e.preventDefault();
  const n = new URLSearchParams({q: $("#q").value.trim()}), country = $("#country")?.value;
  if (country?.startsWith("c-")) n.set("cuisine", country);
  go(href("search", "?" + n));
};
let prompt;  // o navegador avisa quando o app pode ser instalado
addEventListener("beforeinstallprompt", e => { e.preventDefault(); prompt = e; $("#install").hidden = false; });
addEventListener("appinstalled", () => { $("#install").hidden = true; });
$("#install").onclick = async () => { $("#install").hidden = true; await prompt?.prompt(); };
if ("serviceWorker" in navigator) navigator.serviceWorker.register("/sw.js").catch(() => {});
show();
