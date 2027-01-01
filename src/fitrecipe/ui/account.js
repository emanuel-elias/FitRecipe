// Entrar, minha conta e administração. Recebe de app.js o que as telas têm em comum.
const LOGOS = {
  google: '<svg viewBox="0 0 48 48" aria-hidden="true"><path fill="#EA4335" d="M24 9.5c3.54 0 6.71 1.22 9.21 3.6l6.85-6.85C35.9 2.38 30.47 0 24 0 14.62 0 6.51 5.38 2.56 13.22l7.98 6.19C12.43 13.72 17.74 9.5 24 9.5z"/><path fill="#4285F4" d="M46.98 24.55c0-1.57-.15-3.09-.38-4.55H24v9.02h12.94c-.58 2.96-2.26 5.48-4.78 7.18l7.73 6c4.51-4.18 7.09-10.36 7.09-17.65z"/><path fill="#FBBC05" d="M10.53 28.59c-.48-1.45-.76-2.99-.76-4.59s.27-3.14.76-4.59l-7.98-6.19C.92 16.46 0 20.12 0 24c0 3.88.92 7.54 2.56 10.78l7.97-6.19z"/><path fill="#34A853" d="M24 48c6.48 0 11.93-2.13 15.89-5.81l-7.73-6c-2.15 1.45-4.92 2.3-8.16 2.3-6.26 0-11.57-4.22-13.47-9.91l-7.98 6.19C6.51 42.62 14.62 48 24 48z"/></svg>',
  facebook: '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="#0866FF" d="M9.101 23.691v-7.98H6.627v-3.667h2.474v-1.58c0-4.085 1.848-5.978 5.858-5.978.401 0 .955.042 1.468.103a8.68 8.68 0 0 1 1.141.195v3.325a8.623 8.623 0 0 0-.653-.036 26.805 26.805 0 0 0-.733-.009c-.707 0-1.259.096-1.675.309a1.686 1.686 0 0 0-.679.622c-.258.42-.374.995-.374 1.752v1.297h3.919l-.386 2.103-.287 1.564h-3.246v8.245C19.396 23.238 24 18.179 24 12.044c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.628 3.874 10.35 9.101 11.647Z"/></svg>',
  linkedin: '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="#0A66C2" d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433c-1.144 0-2.063-.926-2.063-2.065 0-1.138.92-2.063 2.063-2.063 1.14 0 2.064.925 2.064 2.063 0 1.139-.925 2.065-2.064 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"/></svg>',
  apple: '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12.152 6.896c-.948 0-2.415-1.078-3.96-1.04-2.04.027-3.91 1.183-4.961 3.014-2.117 3.675-.546 9.103 1.519 12.09 1.013 1.454 2.208 3.09 3.792 3.039 1.52-.065 2.09-.987 3.935-.987 1.831 0 2.35.987 3.96.948 1.637-.026 2.676-1.48 3.676-2.948 1.156-1.688 1.636-3.325 1.662-3.415-.039-.013-3.182-1.221-3.22-4.857-.026-3.04 2.48-4.494 2.597-4.559-1.429-2.09-3.623-2.324-4.39-2.376-2-.156-3.675 1.09-4.61 1.09zM15.53 3.83c.843-1.012 1.4-2.427 1.245-3.83-1.207.052-2.662.805-3.532 1.818-.78.896-1.454 2.338-1.273 3.714 1.338.104 2.715-.688 3.559-1.701"/></svg>',
};

/** `app` traz: $, esc, view, t, lang, turn, me, call, go, toast, refresh e left. */
export default app => {
  const {$, esc, view} = app;
  const T = () => app.t.acc;
  const field = (id, label, type, more = "") => `<label for="${id}">${label}</label><input id="${id}" name="${id}" type="${type}" ${more}>`;
  const NEW = 'autocomplete="new-password" minlength="10" maxlength="128" required', NOW = 'autocomplete="current-password" maxlength="128" required';
  const peek = ids => `<label class="peek"><input type="checkbox" data-peek="${ids}">${T().peek}</label>`;
  /** Liga um formulário: trava o botão enquanto envia e mostra o erro junto dele. */
  const wire = (id, job) => {
    const f = $(id);
    if (!f) return;
    f.insertAdjacentHTML("beforeend", '<p class="wrong" role="alert"></p>');
    for (const c of f.querySelectorAll("[data-peek]")) c.onchange = () => c.dataset.peek.split(" ").forEach(i => { $("#" + i, f).type = c.checked ? "text" : "password"; });
    f.onsubmit = async e => {
      e.preventDefault();
      const b = $("button[type=submit]", f), wrong = $(".wrong", f);
      b.disabled = true; wrong.textContent = "";
      try { await job(Object.fromEntries(new FormData(f)), f); } catch (x) { wrong.textContent = x.message; }
      b.disabled = false;
    };
  };
  const inside = path => { try { const u = new URL(path, location.origin); return path.startsWith("/") && u.origin === location.origin ? u.pathname + u.search + u.hash : ""; } catch { return ""; } };
  const social = (next, link, has = []) => {
    const ways = app.me.ways.filter(w => !has.includes(w.id));
    return ways.length ? `<div class="ways">${ways.map(w => w.ready
      ? `<a class="way" href="/auth/${w.id}?${new URLSearchParams({next, lang: app.lang, ...(link && {link: 1})})}">${LOGOS[w.id]}<span>${(link ? T().connect : T().with)(w.label)}</span></a>`
      : `<span class="way off">${LOGOS[w.id]}<span>${(link ? T().connect : T().with)(w.label)}</span></span>`).join("")}</div>${ways.some(w => !w.ready) ? `<p class="note">${T().noKey}</p>` : ""}` : "";
  };
  const errorOf = p => p.get("erro") ? `<p class="alert" role="alert">${esc(T().errors[p.get("erro")] || T().errors.social_failed)}</p>` : "";
  /** Código de um link de e-mail. Sai da barra de endereço assim que é lido. */
  const code = kind => {
    const v = new URLSearchParams(location.hash.slice(1)).get(kind);
    if (v) history.replaceState(null, "", location.pathname + location.search);
    return v;
  };
  const enter = async (next, text) => { await app.refresh(); app.go(next); app.toast(text); };

  function login(p) {
    const next = inside(p.get("next") || "") || app.t.paths.home, key = code("reset"), mode = key ? "reset" : ["criar", "senha"].find(m => p.has(m)) || "";
    if (app.me.user && !key) return app.go(next);
    const to = m => `${app.t.paths.login}?${new URLSearchParams({...(m && {[m]: ""}), ...(p.get("next") && {next: p.get("next")})})}`;
    const title = {"": T().enter, criar: T().create, senha: T().forgot, reset: T().newPass}[mode];
    document.title = `${title} | FitRecipe`;
    const body = {
      "": () => `<form id="lf" class="af">${field("email", T().email, "email", 'autocomplete="username" required maxlength="254"')}${field("password", T().pass, "password", NOW)}${peek("password")}<button type="submit">${T().enter}</button></form>
        <p>${app.me.mail ? `<a data-go href="${to("senha")}">${T().forgot}</a>` : `<span class="note">${T().askAdmin}</span>`}</p>
        <p>${T().noAccount} <a data-go href="${to("criar")}">${T().create}</a></p>`,
      criar: () => `<form id="lf" class="af">${field("name", T().name, "text", 'autocomplete="name" required maxlength="80"')}${field("email", T().email, "email", 'autocomplete="username" required maxlength="254"')}
        ${field("password", T().pass, "password", NEW + ' aria-describedby="ph"')}<small id="ph">${T().passHint}</small>${peek("password")}<button type="submit">${T().create}</button></form>
        <p>${T().hasAccount} <a data-go href="${to("")}">${T().enter}</a></p><p class="note">${T().privacy}</p>`,
      senha: () => `<p class="meta">${T().forgotText}</p><form id="lf" class="af">${field("email", T().email, "email", 'autocomplete="username" required maxlength="254"')}<button type="submit">${T().sendLink}</button></form><p><a data-go href="${to("")}">${T().enter}</a></p>`,
      reset: () => `<form id="lf" class="af">${field("new", T().newPass, "password", NEW + ' aria-describedby="ph"')}<small id="ph">${T().passHint}</small>${peek("new")}<button type="submit">${T().savePass}</button></form>`,
    }[mode]();
    view.innerHTML = `<div class="wrap gate"><h1>${title}</h1>${errorOf(p)}${mode in {"": 1, criar: 1} ? `<p class="meta">${T().why}</p>${social(next)}${app.me.ways.length ? `<p class="or"><span>${T().or}</span></p>` : ""}` : ""}${body}</div>`;
    wire("#lf", async d => {
      if (mode === "senha") { await app.call("POST", "/password/forgot", d); view.querySelector("form").outerHTML = `<p class="done" role="status">${T().sent}</p>`; return; }
      if (mode === "reset") { await app.call("POST", "/password/reset", {token: key, new: d.new}); return enter(app.t.paths.account, T().passOk); }
      await app.call("POST", mode ? "" : "/login", d);
      await enter(next, mode ? T().created : T().hello(app.me.user?.name || ""));
    });
  }

  async function account(p) {
    const u = app.me.user, key = new URLSearchParams(location.hash.slice(1)).get("email");
    if (!u) return app.go(`${app.t.paths.login}?${new URLSearchParams({next: app.t.paths.account + (key ? "#email=" + key : "")})}`);
    document.title = `${T().mine} | FitRecipe`;
    if (code("email")) {
      try { await app.call("POST", "/email/confirm", {token: key}); await app.refresh(); app.toast(T().emailOk); } catch (e) { app.toast(e.message); }
      return account(p);
    }
    const now = id => u.password ? field(id, T().passNow, "password", NOW) : "", label = id => ({google: "Google", facebook: "Facebook", linkedin: "LinkedIn", apple: "Apple"})[id] || id;
    view.innerHTML = `<div class="wrap acc"><div class="bar"><h1>${T().hello(esc(u.name))}</h1><div class="tools">${u.role === "admin" ? `<a class="btn alt" data-go href="${app.t.paths.admin}">${T().admin}</a>` : ""}<button type="button" class="btn alt" id="out">${T().leave}</button></div></div>${errorOf(p)}
    <section><h2>${T().profile}</h2><form id="nf" class="af">${field("name", T().name, "text", `autocomplete="name" required maxlength="80" value="${esc(u.name)}"`)}<button type="submit">${T().save}</button></form></section>
    <section><h2>${T().email}</h2><p>${u.email ? `<b>${esc(u.email)}</b> ${u.verified ? T().verified : T().unverified}` : T().noEmail}</p>
      <details><summary>${u.email ? (app.me.mail && !u.verified ? T().confirmEmail : T().changeEmail) : T().addEmail}</summary><form id="ef" class="af">${field("email", T().newEmail, "email", `autocomplete="email" required maxlength="254" ${u.email && !u.verified && app.me.mail ? `value="${esc(u.email)}"` : ""}`)}${now("epass")}<button type="submit">${app.me.mail ? T().sendLink : T().save}</button></form></details></section>
    <section><h2>${T().pass}</h2><p>${u.password ? T().hasPass : T().noPass}</p>${u.email ? `<details><summary>${u.password ? T().changePass : T().addPass}</summary><form id="pf" class="af">${now("pnow")}${field("new", T().newPass, "password", NEW + ' aria-describedby="ph"')}<small id="ph">${T().passHint}</small>${peek("new")}<button type="submit">${T().savePass}</button></form></details>` : ""}</section>
    <section><h2>${T().linked}</h2><p>${u.providers.length ? T().linkedText : T().linkedNone}</p><ul class="links">${u.providers.map(x => `<li>${LOGOS[x]}<b>${label(x)}</b><button type="button" class="btn alt" data-off="${x}" aria-label="${esc(T().unlink)} ${label(x)}">${T().unlink}</button></li>`).join("")}</ul>${social(app.t.paths.account, true, u.providers)}<p class="wrong" id="lw" role="alert"></p></section>
    <section><h2>${T().data}</h2><p>${T().dataText}</p><div class="acts"><a class="btn alt" href="/api/account/export" download>${T().export}</a><button type="button" class="btn alt" id="all">${T().leaveAll}</button></div>
      <details class="end"><summary>${T().remove}</summary><p>${T().removeText}</p><form id="df" class="af">${now("dpass")}<button type="submit" class="danger">${T().removeGo}</button></form></details></section></div>`;
    const again = async text => { await app.refresh(); await account(new URLSearchParams()); app.toast(text); };
    wire("#nf", async d => { await app.call("PATCH", "", d); await again(T().saved); });
    wire("#ef", async d => { const r = await app.call("PUT", "/email", {email: d.email, password: d.epass}); await again(r.sent ? T().sentNew : T().saved); });
    wire("#pf", async d => { await app.call("PUT", "/password", {new: d.new, password: d.pnow}); await again(T().passOk); });
    wire("#df", async d => { await app.call("POST", "/delete", {password: d.dpass}); await app.left(); app.go(app.t.paths.home); app.toast(T().removed); });
    const out = all => async () => { await app.call("POST", "/logout" + (all ? "?everywhere=true" : "")); await app.left(); app.go(app.t.paths.home); app.toast(T().bye); };
    $("#out").onclick = out(false); $("#all").onclick = out(true);
    for (const b of view.querySelectorAll("[data-off]")) b.onclick = async () => { try { await app.call("DELETE", "/links/" + b.dataset.off); await again(T().saved); } catch (e) { $("#lw").textContent = e.message; } };
  }

  async function admin(p, mine) {
    document.title = `${T().admin} | FitRecipe`;
    if (!app.me.user) return app.go(`${app.t.paths.login}?${new URLSearchParams({next: app.t.paths.admin})}`);
    const q = p.get("q") || "", page = +p.get("p") || 1, base = "/api/admin/users";
    const d = await app.call("GET", `${base}?${new URLSearchParams({q, page})}`);
    if (mine !== app.turn) return;
    const date = s => s ? new Date(s * 1000).toLocaleDateString(app.t.locale) : "–", last = Math.max(1, Math.ceil(d.total / d.size));
    const link = n => `${app.t.paths.admin}?${new URLSearchParams({...(q && {q}), p: n})}`;
    view.innerHTML = `<div class="wrap adm"><div class="bar"><h1>${T().admin}</h1><button type="button" class="btn" id="add">${T().addUser}</button></div>
    <form id="uf" role="search"><label class="vh" for="uq">${T().findUser}</label><input id="uq" type="search" maxlength="100" placeholder="${T().findUser}" value="${esc(q)}"><button type="submit">${app.t.search}</button></form>
    <p class="meta" role="status">${T().people(d.total)}</p>
    <ul class="people">${d.users.map(u => `<li><div><b>${esc(u.name)}</b><span>${esc(u.email || T().noEmail)}</span></div>
      <div class="said">${u.role === "admin" ? `<span>${T().roleAdmin}</span>` : ""}${u.active ? "" : `<span>${T().off}</span>`}${u.email && !u.verified ? `<span>${T().unsure}</span>` : ""}${u.providers.map(x => `<span>${x[0].toUpperCase() + x.slice(1)}</span>`).join("")}</div>
      <small>${T().since(date(u.created), date(u.seen))}</small><div class="two"><button type="button" class="btn alt" data-edit="${u.id}" aria-label="${esc(T().edit + " " + u.name)}">${T().edit}</button>${u.id === app.me.user.id ? "" : `<button type="button" class="btn alt" data-del="${u.id}" aria-label="${esc(T().del + " " + u.name)}">${T().del}</button>`}</div></li>`).join("")}</ul>
    ${last > 1 ? `<nav class="pages" aria-label="${T().pages}">${page > 1 ? `<a class="btn alt" data-go href="${link(page - 1)}">${app.t.back}</a>` : ""}<span>${page} / ${last}</span>${page < last ? `<a class="btn alt" data-go href="${link(page + 1)}">${app.t.next}</a>` : ""}</nav>` : ""}<dialog id="dlg" aria-labelledby="dh"></dialog></div>`;
    $("#uf").onsubmit = e => { e.preventDefault(); app.go(`${app.t.paths.admin}?${new URLSearchParams({q: $("#uq").value.trim()})}`); };
    const box = $("#dlg"), open = (title, html, job) => {
      box.innerHTML = `<h2 id="dh">${title}</h2><form id="xf" class="af">${html}</form>`;
      wire("#xf", job);
      $("#no").onclick = () => box.close();
      box.showModal();
    };
    const buttons = (go, danger) => `<div class="two"><button type="submit" ${danger ? 'class="danger"' : ""}>${go}</button><button type="button" class="btn alt" id="no">${T().cancel}</button></div>`;
    const role = v => `<label for="role">${T().role}</label><select id="role" name="role"><option value="user">${T().roleUser}</option><option value="admin" ${v === "admin" ? "selected" : ""}>${T().roleAdmin}</option></select>`;
    const redo = text => { box.close(); app.go(location.pathname + location.search, true); app.toast(text); };
    $("#add").onclick = () => open(T().addUser, field("name", T().name, "text", 'required maxlength="80" autocomplete="off"') + field("email", T().email, "email", 'required maxlength="254" autocomplete="off"') + role() + buttons(T().addUser), async d => {
      const r = await app.call("POST", base, d);
      if (!r.link) return redo(T().invited);
      box.innerHTML = `<h2 id="dh">${T().linkTitle}</h2><p>${T().linkText}</p><input id="url" aria-labelledby="dh" readonly value="${esc(r.link)}"><div class="two"><button type="button" class="btn" id="cp">${T().copy}</button><button type="button" class="btn alt" id="no">${T().close}</button></div>`;
      $("#cp").onclick = async () => { $("#url").select(); try { await navigator.clipboard.writeText(r.link); app.toast(app.t.copied); } catch {} };
      $("#no").onclick = () => redo(T().saved);
    });
    for (const b of view.querySelectorAll("[data-edit]")) b.onclick = () => {
      const u = d.users.find(x => x.id === b.dataset.edit), me = u.id === app.me.user.id;
      open(T().edit, field("name", T().name, "text", `required maxlength="80" autocomplete="off" value="${esc(u.name)}"`) + (me ? `<p class="note">${T().self}</p>` : role(u.role) + `<label class="peek"><input type="checkbox" name="active" ${u.active ? "checked" : ""}>${T().active}</label>`) + buttons(T().save), async f => {
        await app.call("PATCH", `${base}/${u.id}`, me ? {name: f.name} : {name: f.name, role: f.role, active: "active" in f});
        if (me) await app.refresh();
        redo(T().saved);
      });
    };
    for (const b of view.querySelectorAll("[data-del]")) b.onclick = () => {
      const u = d.users.find(x => x.id === b.dataset.del);
      open(T().delTitle(esc(u.name)), `<p>${T().delText}</p>${buttons(T().del, true)}`, async () => { await app.call("DELETE", `${base}/${u.id}`); redo(T().deleted); });
    };
  }
  return {login, account, admin};
};
