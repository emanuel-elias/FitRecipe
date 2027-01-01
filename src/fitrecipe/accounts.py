"""Contas de usuário: cadastro, sessões, entrada social, receitas salvas e administração, num banco SQLite separado do acervo."""
import base64
import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from threading import BoundedSemaphore

DAY = 86400
SESSION, RECENT = 30 * DAY, 15 * 60
EMAIL = re.compile(r"[^\s@<>()\[\]\\,;:\"']{1,64}@[^\s@<>()\[\]\\,;:\"'.]+(\.[^\s@<>()\[\]\\,;:\"'.]+)+")
SAVED_MAX = 200
SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, email TEXT UNIQUE, verified INTEGER NOT NULL DEFAULT 0, name TEXT NOT NULL, password TEXT,
  role TEXT NOT NULL DEFAULT 'user' CHECK(role IN ('user','admin')), active INTEGER NOT NULL DEFAULT 1, created REAL NOT NULL, seen REAL);
CREATE TABLE IF NOT EXISTS identities(provider TEXT, subject TEXT, user_id TEXT NOT NULL REFERENCES users ON DELETE CASCADE, email TEXT, secret TEXT,
  created REAL NOT NULL, PRIMARY KEY(provider, subject), UNIQUE(user_id, provider));
CREATE TABLE IF NOT EXISTS sessions(hash TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users ON DELETE CASCADE, created REAL NOT NULL, seen REAL NOT NULL);
CREATE INDEX IF NOT EXISTS sessions_user ON sessions(user_id);
CREATE TABLE IF NOT EXISTS tokens(hash TEXT PRIMARY KEY, user_id TEXT NOT NULL REFERENCES users ON DELETE CASCADE, kind TEXT NOT NULL, email TEXT, expires REAL NOT NULL);
CREATE TABLE IF NOT EXISTS saved(user_id TEXT NOT NULL REFERENCES users ON DELETE CASCADE, slug TEXT NOT NULL, at REAL NOT NULL, PRIMARY KEY(user_id, slug));
CREATE TABLE IF NOT EXISTS flows(hash TEXT PRIMARY KEY, browser TEXT NOT NULL, provider TEXT NOT NULL, nonce TEXT NOT NULL, verifier TEXT NOT NULL, next TEXT NOT NULL,
  lang TEXT NOT NULL, user_id TEXT REFERENCES users ON DELETE CASCADE, expires REAL NOT NULL);
CREATE TABLE IF NOT EXISTS tries(who TEXT NOT NULL, at REAL NOT NULL);
CREATE INDEX IF NOT EXISTS tries_who ON tries(who, at);
"""


class AccountError(Exception):
    """Um pedido recusado. `code` escolhe a mensagem e `status` é o código HTTP."""

    def __init__(self, code, status=400):
        super().__init__(code)
        self.code, self.status = code, status


def digest(token):
    """Só o resumo de cada segredo vai para o banco: quem o ler não consegue entrar com ele."""
    return hashlib.sha256(token.encode()).hexdigest()


_cost = dict(n=2**15, r=8, p=3, maxmem=2**26)  # uma das configurações de scrypt que a OWASP recomenda (32 MiB)
_busy = BoundedSemaphore(4)  # 32 MiB por senha: um limite evita que muitas entradas juntas esgotem a memória


def hash_password(password):
    salt = secrets.token_bytes(16)
    with _busy:
        key = hashlib.scrypt(password.encode(), salt=salt, **_cost)
    return "scrypt$" + "$".join(base64.b64encode(x).decode() for x in (salt, key))


_nobody = "scrypt$" + "$".join(base64.b64encode(bytes(n)).decode() for n in (16, 64))


def check_password(password, stored):
    """Sem conta ou sem senha, faz a mesma conta: o tempo de resposta não conta quem tem cadastro."""
    _, salt, key = (stored or _nobody).split("$")
    with _busy:
        got = hashlib.scrypt(password.encode(), salt=base64.b64decode(salt), **_cost)
    return hmac.compare_digest(got, base64.b64decode(key)) and bool(stored)


def clean_email(email):
    email = (email or "").strip().lower()
    if len(email) > 254 or not EMAIL.fullmatch(email):
        raise AccountError("email_bad")
    return email


def clean_name(name):
    name = " ".join("".join(ch if ch.isprintable() else " " for ch in name or "").split())[:80]
    if not name:
        raise AccountError("name_bad")
    return name


def good_password(password, email=None):
    """Tamanho vale mais que símbolos obrigatórios. Recusa o óbvio."""
    low = password.lower()
    if not 10 <= len(password) <= 128:
        raise AccountError("password_size")
    if len(set(low)) < 5 or low in "01234567890123456789 qwertyuiopasdfghjkl abcdefghijklmnopqrstuvwxyz" or re.fullmatch(r"(senha|password|fitrecipe|qwerty)[\d!@#.]*", low) or low == (email or ""):
        raise AccountError("password_weak")
    return password


class Accounts:
    """Tudo o que o site guarda sobre pessoas. Cada método é uma transação."""

    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        os.close(os.open(self.path, os.O_CREAT | os.O_RDWR, 0o600))
        with self._tx() as c:
            for command in SCHEMA.split(";"):
                c.execute(command)

    @contextmanager
    def _tx(self):
        c = sqlite3.connect(self.path, timeout=15, isolation_level=None)
        try:
            c.row_factory = sqlite3.Row
            c.execute("PRAGMA foreign_keys=ON")
            c.execute("PRAGMA secure_delete=ON")
            c.execute("BEGIN IMMEDIATE")
            try:
                yield c
            except BaseException:
                c.execute("ROLLBACK")
                raise
            c.execute("COMMIT")
        finally:
            c.close()

    # -- limites ---------------------------------------------------------------
    def limit(self, *rules):
        """Cada regra é (chave, máximo, segundos). Conta a tentativa e recusa quando passa do máximo."""
        now = time.time()
        with self._tx() as c:
            c.execute("DELETE FROM tries WHERE at < ?", (now - DAY,))
            over = any(c.execute("SELECT count(*) FROM tries WHERE who=? AND at>?", (digest(k), now - span)).fetchone()[0] >= top for k, top, span in rules)
            if not over:
                c.executemany("INSERT INTO tries VALUES(?,?)", [(digest(k), now) for k, _, _ in rules])
        if over:
            raise AccountError("slow_down", 429)

    # -- conta -----------------------------------------------------------------
    @staticmethod
    def _insert(c, name, email=None, password=None, verified=False, role="user"):
        uid = secrets.token_hex(12)
        try:
            c.execute("INSERT INTO users(id,email,verified,name,password,role,created) VALUES(?,?,?,?,?,?,?)", (uid, email, verified, name, password, role, time.time()))
        except sqlite3.IntegrityError:
            raise AccountError("email_taken", 409) from None
        return uid

    def register(self, name, email, password):
        name, email = clean_name(name), clean_email(email)
        key = hash_password(good_password(password, email))
        with self._tx() as c:
            return self._insert(c, name, email, key)

    def login(self, email, password):
        with self._tx() as c:
            u = c.execute("SELECT id, password, active FROM users WHERE email=?", ((email or "").strip().lower(),)).fetchone()
        if not check_password(password, u and u["password"]):
            raise AccountError("login_bad", 401)
        if not u["active"]:
            raise AccountError("suspended", 403)
        return u["id"]

    def find(self, email):
        with self._tx() as c:
            u = c.execute("SELECT id FROM users WHERE email=?", ((email or "").strip().lower(),)).fetchone()
        return u and u["id"]

    def profile(self, uid):
        """O que a própria pessoa vê da sua conta."""
        with self._tx() as c:
            u = c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
            if not u:
                raise AccountError("missing", 404)
            links = [r["provider"] for r in c.execute("SELECT provider FROM identities WHERE user_id=? ORDER BY created", (uid,))]
            n = c.execute("SELECT count(*) FROM sessions WHERE user_id=?", (uid,)).fetchone()[0]
        return {"id": u["id"], "name": u["name"], "email": u["email"], "verified": bool(u["verified"]), "role": u["role"], "password": bool(u["password"]),
                "providers": links, "sessions": n, "created": u["created"]}

    def export(self, uid):
        """Cópia de tudo o que está ligado à conta, sem segredos."""
        out = self.profile(uid)
        with self._tx() as c:
            out["identities"] = [dict(r) for r in c.execute("SELECT provider, subject, email, created FROM identities WHERE user_id=?", (uid,))]
            out["saved"] = [dict(r) for r in c.execute("SELECT slug, at FROM saved WHERE user_id=? ORDER BY at", (uid,))]
            out["sessions"] = [dict(r) for r in c.execute("SELECT created, seen FROM sessions WHERE user_id=?", (uid,))]
        return out

    def rename(self, uid, name):
        with self._tx() as c:
            c.execute("UPDATE users SET name=? WHERE id=?", (clean_name(name), uid))

    def set_email(self, uid, email, verified=False):
        email = clean_email(email)
        with self._tx() as c:
            try:
                c.execute("UPDATE users SET email=?, verified=? WHERE id=?", (email, verified, uid))
            except sqlite3.IntegrityError:
                raise AccountError("email_taken", 409) from None
            c.execute("DELETE FROM tokens WHERE user_id=?", (uid,))

    def set_password(self, uid, password, keep=None):
        """Troca a senha e encerra as outras sessões."""
        with self._tx() as c:
            email = c.execute("SELECT email FROM users WHERE id=?", (uid,)).fetchone()["email"]
        if not email:
            raise AccountError("email_first")
        key = hash_password(good_password(password, email))
        with self._tx() as c:
            c.execute("UPDATE users SET password=? WHERE id=?", (key, uid))
            c.execute("DELETE FROM sessions WHERE user_id=? AND hash IS NOT ?", (uid, keep and digest(keep)))
            c.execute("DELETE FROM tokens WHERE user_id=?", (uid,))

    def confirm_owner(self, uid, session, password):
        """Antes de um passo delicado: a senha atual ou, em conta só com entrada social, uma entrada recente."""
        with self._tx() as c:
            u = c.execute("SELECT password FROM users WHERE id=?", (uid,)).fetchone()
            s = c.execute("SELECT created FROM sessions WHERE hash=?", (digest(session),)).fetchone()
        if u["password"]:
            if not check_password(password or "", u["password"]):
                raise AccountError("password_wrong", 403)
        elif not s or time.time() - s["created"] > RECENT:
            raise AccountError("enter_again", 403)

    def delete(self, uid):
        """Apaga a conta e, em cascata, sessões, ligações sociais, códigos e receitas salvas. Devolve os segredos que a origem precisa revogar."""
        with self._tx() as c:
            links = [dict(r) for r in c.execute("SELECT provider, secret FROM identities WHERE user_id=? AND secret IS NOT NULL", (uid,))]
            c.execute("DELETE FROM users WHERE id=?", (uid,))
        return links

    # -- sessões ---------------------------------------------------------------
    def open_session(self, uid):
        token, now = secrets.token_urlsafe(32), time.time()
        with self._tx() as c:
            u = c.execute("SELECT active FROM users WHERE id=?", (uid,)).fetchone()
            if not u or not u["active"]:
                raise AccountError("suspended", 403)
            c.execute("DELETE FROM sessions WHERE seen < ?", (now - SESSION,))
            c.execute("INSERT INTO sessions VALUES(?,?,?,?)", (digest(token), uid, now, now))
            c.execute("UPDATE users SET seen=? WHERE id=?", (now, uid))
        return token

    def session_user(self, token):
        """A pessoa dona da sessão, ou None. A sessão vale 30 dias depois do último uso."""
        if not token:
            return None
        now = time.time()
        with self._tx() as c:
            r = c.execute("SELECT s.seen, u.id, u.role FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.hash=? AND s.seen>? AND u.active", (digest(token), now - SESSION)).fetchone()
            if r and now - r["seen"] > 3600:
                c.execute("UPDATE sessions SET seen=? WHERE hash=?", (now, digest(token)))
                c.execute("UPDATE users SET seen=? WHERE id=?", (now, r["id"]))
        return r and {"id": r["id"], "role": r["role"]}

    def close_session(self, token):
        with self._tx() as c:
            c.execute("DELETE FROM sessions WHERE hash=?", (digest(token),))

    def close_all(self, uid, keep=None):
        with self._tx() as c:
            c.execute("DELETE FROM sessions WHERE user_id=? AND hash IS NOT ?", (uid, keep and digest(keep)))

    # -- links por e-mail --------------------------------------------------------
    def make_token(self, uid, kind, hours, email=None):
        """Código de uso único. Um novo do mesmo tipo anula o anterior."""
        token = secrets.token_urlsafe(32)
        with self._tx() as c:
            c.execute("DELETE FROM tokens WHERE (user_id=? AND kind=?) OR expires < ?", (uid, kind, time.time()))
            c.execute("INSERT INTO tokens VALUES(?,?,?,?,?)", (digest(token), uid, kind, email, time.time() + hours * 3600))
        return token

    @staticmethod
    def _use(c, token, kind):
        r = c.execute("SELECT user_id, email FROM tokens WHERE hash=? AND kind=? AND expires>?", (digest(token), kind, time.time())).fetchone()
        if not r:
            raise AccountError("link_bad")
        return r

    def confirm_email(self, token, uid):
        with self._tx() as c:
            r = self._use(c, token, "email")
            if r["user_id"] != uid:
                raise AccountError("link_bad")
            try:
                c.execute("UPDATE users SET email=?, verified=1 WHERE id=?", (r["email"], r["user_id"]))
            except sqlite3.IntegrityError:
                raise AccountError("email_taken", 409) from None
            c.execute("DELETE FROM tokens WHERE user_id=?", (r["user_id"],))
        return r["user_id"]

    def reset_password(self, token, password):
        """Quem abriu o link provou ser dono do e-mail: a senha muda e todas as sessões caem."""
        with self._tx() as c:
            r = self._use(c, token, "reset")
        key = hash_password(good_password(password, r["email"]))
        with self._tx() as c:
            uid = self._use(c, token, "reset")["user_id"]
            self._claim(c, uid)
            c.execute("UPDATE users SET password=? WHERE id=?", (key, uid))
        return uid

    @staticmethod
    def _claim(c, uid):
        """O dono do e-mail assume a conta. Se o e-mail nunca tinha sido confirmado, quem a criou pode ser outra pessoa: perde todos os acessos."""
        if not c.execute("SELECT verified FROM users WHERE id=?", (uid,)).fetchone()["verified"]:
            c.execute("DELETE FROM identities WHERE user_id=?", (uid,))
            c.execute("UPDATE users SET password=NULL, verified=1 WHERE id=?", (uid,))
        c.execute("DELETE FROM sessions WHERE user_id=?", (uid,))
        c.execute("DELETE FROM tokens WHERE user_id=?", (uid,))

    # -- entrada social ----------------------------------------------------------
    def start_flow(self, provider, next_page, lang, uid=None):
        """Guarda por dez minutos o que a volta do provedor precisa provar. Devolve state, código do navegador, nonce e verificador PKCE."""
        state, browser, nonce, verifier = (secrets.token_urlsafe(32) for _ in range(4))
        with self._tx() as c:
            c.execute("DELETE FROM flows WHERE expires < ?", (time.time(),))
            c.execute("INSERT INTO flows VALUES(?,?,?,?,?,?,?,?,?)", (digest(state), digest(browser), provider, nonce, verifier, next_page, lang, uid, time.time() + 600))
        return state, browser, nonce, verifier

    def end_flow(self, provider, state, browser):
        """Uso único, e só no navegador que começou."""
        with self._tx() as c:
            r = c.execute("SELECT * FROM flows WHERE hash=? AND provider=? AND expires>?", (digest(state), provider, time.time())).fetchone()
            if r and browser and hmac.compare_digest(r["browser"], digest(browser)):
                c.execute("DELETE FROM flows WHERE hash=?", (r["hash"],))
                return dict(r)
        raise AccountError("social_expired")

    def social(self, provider, who, uid=None):
        """Entra, cadastra ou liga a conta social. `who` traz subject, name, email, verified, trusted e secret.

        O identificador do provedor é a chave, nunca o e-mail. Uma conta existente só é ligada sozinha quando o provedor
        é a autoridade sobre aquele e-mail (`trusted`); nos outros casos a pessoa entra do jeito antigo e liga em Minha conta.
        """
        try:
            email = clean_email(who.get("email"))
        except AccountError:
            email = None
        with self._tx() as c:
            owner = lambda: email and c.execute("SELECT id, active FROM users WHERE email=?", (email,)).fetchone()
            known = c.execute("SELECT user_id FROM identities WHERE provider=? AND subject=?", (provider, who["subject"])).fetchone()
            if known:
                if uid and uid != known["user_id"]:
                    raise AccountError("social_other", 409)
                if who.get("secret"):
                    c.execute("UPDATE identities SET secret=? WHERE provider=? AND subject=?", (who["secret"], provider, who["subject"]))
                return known["user_id"]
            if uid:
                if email and not owner():
                    c.execute("UPDATE users SET email=?, verified=? WHERE id=? AND email IS NULL", (email, bool(who.get("verified")), uid))
            elif mine := owner():
                if not who.get("trusted"):
                    raise AccountError("social_email", 409)
                if not mine["active"]:
                    raise AccountError("suspended", 403)
                uid = mine["id"]
                if not c.execute("SELECT verified FROM users WHERE id=?", (uid,)).fetchone()["verified"]:
                    self._claim(c, uid)
            else:
                name = who.get("name") or (email or "").split("@")[0] or provider.title()
                uid = self._insert(c, clean_name(name), email, verified=bool(email and who.get("verified")))
            try:
                c.execute("INSERT INTO identities VALUES(?,?,?,?,?,?)", (provider, who["subject"], uid, email, who.get("secret"), time.time()))
            except sqlite3.IntegrityError:
                raise AccountError("social_twice", 409) from None
        return uid

    def unlink(self, uid, provider):
        """Desliga uma conta social, desde que sobre outro jeito de entrar."""
        with self._tx() as c:
            n = c.execute("SELECT count(*) FROM identities WHERE user_id=?", (uid,)).fetchone()[0]
            if n < 2 and not c.execute("SELECT password FROM users WHERE id=?", (uid,)).fetchone()["password"]:
                raise AccountError("last_way", 409)
            r = c.execute("SELECT provider, secret FROM identities WHERE user_id=? AND provider=?", (uid, provider)).fetchone()
            c.execute("DELETE FROM identities WHERE user_id=? AND provider=?", (uid, provider))
        return [dict(r)] if r and r["secret"] else []

    # -- receitas salvas -----------------------------------------------------------
    def saved(self, uid):
        with self._tx() as c:
            return [r["slug"] for r in c.execute("SELECT slug FROM saved WHERE user_id=? ORDER BY at DESC, rowid DESC", (uid,))]

    def save(self, uid, slugs):
        """Junta receitas à lista, da mais antiga para a mais nova."""
        now = time.time()
        with self._tx() as c:
            c.executemany("INSERT OR IGNORE INTO saved VALUES(?,?,?)", [(uid, s, now + i / 1e4) for i, s in enumerate(slugs)])
            c.execute("DELETE FROM saved WHERE user_id=? AND slug NOT IN (SELECT slug FROM saved WHERE user_id=? ORDER BY at DESC LIMIT ?)", (uid, uid, SAVED_MAX))

    def unsave(self, uid, slug):
        with self._tx() as c:
            c.execute("DELETE FROM saved WHERE user_id=? AND slug=?", (uid, slug))

    # -- administração ---------------------------------------------------------------
    def users(self, q="", page=1, size=20):
        like = "%" + re.sub(r"([%_\\])", r"\\\1", q.strip()) + "%"
        where = "FROM users WHERE name LIKE ? ESCAPE '\\' OR ifnull(email,'') LIKE ? ESCAPE '\\'"
        with self._tx() as c:
            total = c.execute("SELECT count(*) " + where, (like, like)).fetchone()[0]
            rows = [dict(r) for r in c.execute("SELECT id, name, email, verified, role, active, created, seen, password IS NOT NULL AS password, (SELECT group_concat(provider) FROM identities "
                                               "WHERE user_id=users.id) AS providers " + where + " ORDER BY created DESC LIMIT ? OFFSET ?", (like, like, size, (page - 1) * size))]
        for r in rows:
            r.update(verified=bool(r["verified"]), active=bool(r["active"]), password=bool(r["password"]), providers=(r["providers"] or "").split(",") if r["providers"] else [])
        return {"total": total, "page": page, "size": size, "users": rows}

    def create(self, name, email, role="user"):
        """Cadastro feito por quem administra: sem senha, que a pessoa cria pelo link."""
        with self._tx() as c:
            return self._insert(c, clean_name(name), clean_email(email), role=role)

    def manage(self, uid, name=None, role=None, active=None):
        with self._tx() as c:
            if not c.execute("SELECT 1 FROM users WHERE id=?", (uid,)).fetchone():
                raise AccountError("missing", 404)
            if name is not None:
                c.execute("UPDATE users SET name=? WHERE id=?", (clean_name(name), uid))
            if role is not None:
                c.execute("UPDATE users SET role=? WHERE id=?", (role, uid))
            if active is not None:
                c.execute("UPDATE users SET active=? WHERE id=?", (active, uid))
                if not active:
                    c.execute("DELETE FROM sessions WHERE user_id=?", (uid,))
                    c.execute("DELETE FROM tokens WHERE user_id=?", (uid,))
