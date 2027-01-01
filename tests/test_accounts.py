import base64
import json
import time
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import encode_dss_signature
from fastapi.testclient import TestClient

from fitrecipe import account_api, accounts, api, social

ME, PW = "/api/account", "feijao arroz couve"
KEY = ec.generate_private_key(ec.SECP256R1())
PEM = KEY.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()


@pytest.fixture(autouse=True)
def site(tmp_path, monkeypatch):
    """Banco novo, senha barata de calcular e chaves de mentira para os quatro serviços."""
    a = accounts.Accounts(tmp_path / "a.db")
    monkeypatch.setattr(account_api, "accounts", lambda: a)
    monkeypatch.setitem(accounts._cost, "n", 2)
    for _, _, _, _, names in social.PROVIDERS.values():
        for n in names:
            monkeypatch.setenv(n, PEM.replace("\n", "\\n") if n == "APPLE_PRIVATE_KEY" else n.lower())
    return a


@pytest.fixture
def mail(monkeypatch):
    out = []
    for k, v in {"SMTP": "smtp://x", "SENDER": "a@b.co", "SITE": "http://testserver"}.items():
        monkeypatch.setattr(account_api, k, v)
    monkeypatch.setattr(account_api, "send", lambda to, kind, link, lang: out.append((to, kind, link.split("=")[-1])))
    return out


def new(https=False):
    return TestClient(api.app, base_url="https://testserver" if https else "http://testserver", follow_redirects=False)


def person(email="ana@exemplo.com", name="Ana"):
    c = new()
    r = c.post(ME, json={"name": name, "email": email, "password": PW})
    assert r.status_code == 201, r.text
    return c


def user(c):
    return c.get(ME).json()["user"]


def test_password_account_from_start_to_end(site):
    c = person(" Ana@Exemplo.com ")
    assert user(c)["email"] == "ana@exemplo.com" and not user(c)["verified"] and "password" in user(c)
    assert c.patch(ME, json={"name": "  Ana\n Lima "}).json()["user"]["name"] == "Ana Lima"
    assert c.put(ME + "/email", json={"email": "b@exemplo.com"}).status_code == 403
    assert c.put(ME + "/email", json={"email": "b@exemplo.com", "password": PW}).json()["user"]["email"] == "b@exemplo.com"
    other = new()
    assert other.post(ME + "/login", json={"email": "B@exemplo.com", "password": PW}).status_code == 200
    assert c.put(ME + "/password", json={"new": "outra senha longa", "password": "errada"}).status_code == 403
    assert c.put(ME + "/password", json={"new": "outra senha longa", "password": PW}).status_code == 200
    assert user(c) and user(other) is None  # trocar a senha derruba os outros aparelhos
    assert c.post(ME + "/saved", json={"slugs": ["x"]}).json() == {"slugs": ["x"]}
    assert c.post(ME + "/delete", json={"password": "errada"}).status_code == 403
    assert c.post(ME + "/delete", json={"password": "outra senha longa"}).status_code == 200
    assert user(c) is None
    with site._tx() as db:
        assert [db.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in ("users", "sessions", "saved", "tokens", "identities")] == [0] * 5


@pytest.mark.parametrize("change,code", [({"email": "sem-arroba"}, "email_bad"), ({"email": "a@b.co\r\nBcc: c@d.co"}, "email_bad"), ({"password": "curta"}, "password_size"),
                                         ({"password": "aaaaaaaaaaaaaa"}, "password_weak"), ({"password": "1234567890"}, "password_weak"), ({"name": " "}, "name_bad")])
def test_bad_registration(change, code):
    r = new().post(ME, json={"name": "A", "email": "a@b.co", "password": PW, **change})
    assert r.status_code == 400 and r.json()["code"] == code


def test_same_email_twice_and_language():
    person()
    r = new().post(ME + "?lang=en", json={"name": "B", "email": "ANA@exemplo.com", "password": PW})
    assert r.status_code == 409 and "already exists" in r.json()["detail"]


def test_nothing_secret_is_stored_or_returned(site):
    c = person()
    token = c.cookies["fit_session"]
    raw = b"".join(p.read_bytes() for p in site.path.parent.iterdir())
    assert token.encode() not in raw and PW.encode() not in raw
    assert site.path.stat().st_mode & 0o077 == 0
    text = c.get(ME + "/export").text
    assert "scrypt" not in text and accounts.digest(token) not in text


def test_cookie_flags():
    r = new(https=True).post(ME, json={"name": "A", "email": "a@b.co", "password": PW})
    cookie = r.headers["set-cookie"]
    assert cookie.startswith("__Host-fit=") and all(x in cookie for x in ("HttpOnly", "Secure", "SameSite=lax", "Path=/")) and "Domain" not in cookie
    assert r.headers["cache-control"] == "no-store"


def test_login_hides_who_exists_and_slows_guessing():
    person()
    c = new()
    a, b = (c.post(ME + "/login", json={"email": e, "password": "nao e esta"}) for e in ("ana@exemplo.com", "ninguem@exemplo.com"))
    assert (a.status_code, a.json()) == (b.status_code, b.json()) == (401, a.json())
    for _ in range(7):
        c.post(ME + "/login", json={"email": "ana@exemplo.com", "password": "nao e esta"})
    assert c.post(ME + "/login", json={"email": "ana@exemplo.com", "password": PW}).status_code == 429


def test_other_sites_cannot_change_anything():
    c = person()
    for h in ({"Origin": "https://mau.example"}, {"Sec-Fetch-Site": "cross-site"}, {"Sec-Fetch-Site": "same-site"}, {"Origin": "null"}):
        assert c.post(ME + "/logout", headers=h).status_code == 403
    assert c.patch(ME, json={"name": "Z"}, headers={"Origin": "http://testserver", "Sec-Fetch-Site": "same-origin"}).status_code == 200


def test_everything_private_needs_a_session():
    c = new()
    for method, path in [("PATCH", ""), ("PUT", "/email"), ("PUT", "/password"), ("GET", "/export"), ("POST", "/delete"), ("GET", "/saved"), ("POST", "/saved"), ("DELETE", "/saved/x"),
                         ("DELETE", "/links/google"), ("POST", "/email/confirm")]:
        body = {"name": "a", "email": "a@b.co", "new": PW, "slugs": [], "token": "x"}
        assert c.request(method, ME + path, json=None if method == "GET" else body).status_code == 401, path


def test_saved_recipes_belong_to_each_account():
    a, b = person(), person("bia@exemplo.com", "Bia")
    a.post(ME + "/saved", json={"slugs": ["velha", "nova"]})
    assert a.get(ME + "/saved").json()["slugs"] == ["nova", "velha"] and b.get(ME + "/saved").json()["slugs"] == []
    b.delete(ME + "/saved/nova")
    assert a.delete(ME + "/saved/velha").json()["slugs"] == ["nova"]
    a.post(ME + "/saved", json={"slugs": [str(i) for i in range(200)]})
    assert len(a.get(ME + "/saved").json()["slugs"]) == accounts.SAVED_MAX


def test_reset_and_confirm_by_email(mail):
    c = person()
    to, kind, token = mail.pop()
    assert (to, kind) == ("ana@exemplo.com", "email")
    assert person("mal@exemplo.com").post(ME + "/email/confirm", json={"token": token}).status_code == 400  # outra conta
    assert c.post(ME + "/email/confirm", json={"token": token}).status_code == 200 and user(c)["verified"]
    assert c.post(ME + "/email/confirm", json={"token": token}).status_code == 400  # uma vez só
    mail.clear()
    c.put(ME + "/email", json={"email": "novo@exemplo.com", "password": PW})
    assert user(c)["email"] == "ana@exemplo.com"  # só troca depois do clique
    c.post(ME + "/email/confirm", json={"token": mail.pop()[2]})
    assert user(c)["email"] == "novo@exemplo.com"
    a, b = (new().post(ME + "/password/forgot", json={"email": e}) for e in ("novo@exemplo.com", "ninguem@exemplo.com"))
    assert a.json() == b.json() and len(mail) == 1
    d = new()
    assert d.post(ME + "/password/reset", json={"token": mail[0][2], "new": "curta"}).status_code == 400
    assert d.post(ME + "/password/reset", json={"token": mail[0][2], "new": "senha bem nova"}).status_code == 200
    assert user(d) and user(c) is None
    assert d.post(ME + "/password/reset", json={"token": mail[0][2], "new": "senha bem nova"}).status_code == 400


def test_old_link_expires(site, mail, monkeypatch):
    c = person()
    now = time.time()
    monkeypatch.setattr(accounts.time, "time", lambda: now + 25 * 3600)
    assert c.post(ME + "/email/confirm", json={"token": mail[0][2]}).status_code == 400
    monkeypatch.setattr(accounts.time, "time", lambda: now + 40 * accounts.DAY)
    assert user(c) is None


def test_admin_manages_users(site):
    boss, c = person("chefe@exemplo.com", "Chefe"), person()
    users = "/api/admin/users"
    assert new().get(users).status_code == 401 and c.get(users).status_code == 403
    site.manage(site.find("chefe@exemplo.com"), role="admin")
    assert boss.get(users, params={"q": "ana@"}).json()["total"] == 1 and boss.get(users, params={"q": "%"}).json()["total"] == 0
    uid, me = user(c)["id"], user(boss)["id"]
    assert boss.patch(f"{users}/{uid}", json={"name": "Ana B", "active": False}).status_code == 200
    assert user(c) is None
    assert new().post(ME + "/login", json={"email": "ana@exemplo.com", "password": PW}).json()["code"] == "suspended"
    assert boss.patch(f"{users}/{me}", json={"role": "user"}).status_code == 409 and boss.delete(f"{users}/{me}").status_code == 409
    made = boss.post(users, json={"name": "Caio", "email": "caio@exemplo.com"}).json()
    assert made["link"].startswith("http://testserver/entrar#reset=")
    assert new().post(ME + "/password/reset", json={"token": made["link"].split("=")[1], "new": PW}).json()["user"]["name"] == "Caio"
    assert boss.delete(f"{users}/{uid}").status_code == 200 and boss.delete(f"{users}/{uid}").status_code == 404
    assert boss.patch(f"{users}/{made['id']}", json={"role": "dono"}).status_code == 422


# -- entrada social ------------------------------------------------------------
def jwt(claims):
    return "x." + base64.urlsafe_b64encode(json.dumps(claims).encode()).rstrip(b"=").decode() + ".x"


class Provider:
    """Faz o papel dos quatro serviços: guarda cada pedido e responde como eles."""

    def __init__(self, monkeypatch):
        self.asked, self.who = [], {}
        monkeypatch.setattr(httpx, "request", self)
        monkeypatch.setattr(httpx, "post", lambda url, **k: self("POST", url, **k))

    def __call__(self, method, url, **k):
        self.asked.append((url, k))
        if "revoke" in url:
            return httpx.Response(200, request=httpx.Request(method, url))
        if "userinfo" in url or url.endswith("/me"):
            return httpx.Response(200, json=self.who)
        return httpx.Response(200, json={"access_token": "at", "refresh_token": "rt-secreto", "id_token": jwt({**self.base, **self.who})})

    def run(self, c, provider, who, link=False, change=None, **extra):
        go = c.get(f"/auth/{provider}", params={"next": "/salvas", "link": link})
        if not go.headers["location"].startswith("https://"):
            return go
        q = {k: v[0] for k, v in parse_qs(urlsplit(go.headers["location"]).query).items()}
        self.q, self.who = q, who
        self.base = {"iss": social.ISSUERS.get(provider, ("",))[0], "aud": q["client_id"], "exp": time.time() + 60, "nonce": q.get("nonce"), **(change or {})}
        data = {"code": "abc", "state": q["state"], **extra}
        back = f"/auth/{provider}/callback"
        return c.post(back, data=data) if provider == "apple" else c.get(back, params=data)


@pytest.fixture
def world(monkeypatch):
    return Provider(monkeypatch)


GMAIL = {"sub": "g1", "email": "ana@gmail.com", "email_verified": True, "name": "Ana"}


def test_google(world):
    c = new()
    r = world.run(c, "google", GMAIL)
    assert r.status_code == 303 and r.headers["location"] == "/salvas"
    assert user(c)["providers"] == ["google"] and user(c)["verified"] and not user(c)["password"]
    url, sent = world.asked[0]
    assert world.q["code_challenge"] == social._b64(__import__("hashlib").sha256(sent["data"]["code_verifier"].encode()).digest())
    assert world.q["redirect_uri"] == sent["data"]["redirect_uri"] == "http://testserver/auth/google/callback"
    again = new()
    world.run(again, "google", {**GMAIL, "email": "mudou@gmail.com"})
    assert user(again)["id"] == user(c)["id"]  # vale o identificador, não o e-mail


@pytest.mark.parametrize("change", [{"iss": "https://mau.example"}, {"aud": "outro"}, {"exp": 1}, {"nonce": "outro"}])
def test_id_token_is_checked(world, change):
    c = new()
    assert "erro=social_failed" in world.run(c, "google", GMAIL, change=change).headers["location"] and user(c) is None


def test_state_works_once_and_only_in_the_same_browser(world):
    c, other = new(), new()
    world.run(c, "google", GMAIL)
    back = "/auth/google/callback"
    assert "social_expired" in c.get(back, params={"code": "abc", "state": world.q["state"]}).headers["location"]
    go = c.get("/auth/google")
    state = parse_qs(urlsplit(go.headers["location"]).query)["state"][0]
    assert "social_expired" in other.get(back, params={"code": "abc", "state": state}).headers["location"]
    assert "social_expired" in c.get("/auth/linkedin/callback", params={"code": "abc", "state": state}).headers["location"]
    state = parse_qs(urlsplit(c.get("/auth/google").headers["location"]).query)["state"][0]
    assert "social_cancelled" in c.get(back, params={"error": "access_denied", "state": state}).headers["location"]


@pytest.mark.parametrize("bad", ["https://mau.example", "//mau.example", "/\\mau.example", "/a\r\nX: y"])
def test_never_returns_to_another_site(bad):
    assert account_api.local(bad) == "/"


def test_facebook_without_email_and_linkedin(world):
    c = new()
    world.run(c, "facebook", {"id": "f1", "name": "Ana"})
    assert user(c)["email"] is None and user(c)["providers"] == ["facebook"]
    url, sent = world.asked[-1]
    assert url.endswith("/me") and len(sent["params"]["appsecret_proof"]) == 64
    assert c.delete(ME + "/links/facebook").status_code == 409  # único jeito de entrar
    assert c.put(ME + "/password", json={"new": PW}).json()["code"] == "email_first"
    d = new()
    world.run(d, "linkedin", {"sub": "l1", "name": "Bia", "email": "bia@exemplo.com", "email_verified": True})
    assert user(d)["verified"] and user(d)["name"] == "Bia"


def test_apple_posts_back_and_is_revoked_on_delete(site, world):
    c = new(https=True)
    who = {"sub": "a1", "email": "x@privaterelay.appleid.com", "email_verified": "true"}
    r = world.run(c, "apple", who, user=json.dumps({"name": {"firstName": "Ana", "lastName": "Lima"}}))
    assert r.status_code == 303 and user(c)["name"] == "Ana Lima" and world.q["response_mode"] == "form_post"
    head, body, sig = world.asked[0][1]["data"]["client_secret"].split(".")
    raw = base64.urlsafe_b64decode(sig + "==")
    KEY.public_key().verify(encode_dss_signature(int.from_bytes(raw[:32], "big"), int.from_bytes(raw[32:], "big")), f"{head}.{body}".encode(), ec.ECDSA(hashes.SHA256()))
    assert b"rt-secreto" not in site.path.read_bytes()
    assert c.post(ME + "/delete", json={}).status_code == 200
    assert world.asked[-1][0].endswith("/auth/revoke") and world.asked[-1][1]["data"]["token"] == "rt-secreto"


def test_existing_account_is_only_joined_when_the_provider_owns_the_email(world, mail):
    c = person("ana@gmail.com")
    for provider, who in [("facebook", {"id": "f", "name": "X", "email": "ana@gmail.com"}), ("linkedin", {"sub": "l", "email": "ana@gmail.com", "email_verified": True}),
                          ("google", {"sub": "g", "email": "ana@gmail.com", "email_verified": False})]:
        assert "social_email" in world.run(new(), provider, who).headers["location"]
    c.post(ME + "/email/confirm", json={"token": mail[0][2]})
    d = new()
    world.run(d, "google", GMAIL)
    assert user(d)["id"] == user(c)["id"] and user(d)["password"]
    work = person("ana@empresa.com")
    assert "social_email" in world.run(new(), "google", {"sub": "w", "email": "ana@empresa.com", "email_verified": True}).headers["location"]
    world.run(work, "google", {"sub": "w", "email": "ana@empresa.com", "email_verified": True}, link=True)
    assert user(work)["providers"] == ["google"]


def test_squatter_loses_the_account_when_the_owner_arrives(world):
    """Alguém cadastra o e-mail de outra pessoa e espera. Quando a dona entra com o Google, quem cadastrou perde senha, sessão e ligações."""
    bad = person("ana@gmail.com", "Golpista")
    world.run(bad, "facebook", {"id": "mau", "name": "Golpista"}, link=True)
    assert user(bad)["providers"] == ["facebook"]
    c = new()
    world.run(c, "google", GMAIL)
    assert user(bad) is None and user(c)["providers"] == ["google"] and not user(c)["password"]
    assert new().post(ME + "/login", json={"email": "ana@gmail.com", "password": PW}).status_code == 401


def test_link_and_unlink(world):
    c, d = person(), person("bia@exemplo.com", "Bia")
    assert world.run(new(), "google", GMAIL, link=True).headers["location"] == "/entrar?erro=sign_in"
    world.run(c, "google", GMAIL, link=True)
    assert user(c)["providers"] == ["google"] and user(c)["email"] == "ana@exemplo.com"
    assert "/conta?erro=social_other" in world.run(d, "google", GMAIL, link=True).headers["location"]
    assert "social_twice" in world.run(c, "google", {**GMAIL, "sub": "g2", "email": "z@gmail.com"}, link=True).headers["location"]
    assert c.delete(ME + "/links/google").json()["user"]["providers"] == []


def test_social_only_account_needs_a_recent_sign_in(site, world):
    c = new()
    world.run(c, "google", GMAIL)
    with site._tx() as db:
        db.execute("UPDATE sessions SET created=created-3600")
    assert c.post(ME + "/delete", json={}).json()["code"] == "enter_again"


def test_provider_down(world, monkeypatch):
    def down(*_, **__):
        raise httpx.ConnectTimeout("x")
    monkeypatch.setattr(httpx, "request", down)
    assert "social_failed" in world.run(new(), "google", GMAIL).headers["location"]


def test_ways_without_keys(monkeypatch):
    monkeypatch.delenv("GOOGLE_CLIENT_SECRET")
    assert {w["id"]: w["ready"] for w in new().get(ME).json()["ways"]} == {"google": False, "facebook": True, "linkedin": True, "apple": True}
    monkeypatch.setattr(account_api, "SITE", "https://fit.example")
    assert [w["id"] for w in new().get(ME).json()["ways"]] == ["facebook", "linkedin", "apple"]
    assert new().get("/auth/google").headers["location"] == "/entrar?erro=social_failed"


def test_pages():
    for p in ("/entrar", "/en/sign-in", "/conta", "/en/account", "/admin", "/en/admin"):
        assert new().get(p).status_code == 200


def test_email_is_sent_with_tls_and_decoded_login(monkeypatch):
    log = []

    class Smtp:
        def __init__(self, host, port, timeout):
            log.append((host, port))
        __enter__ = lambda self: self
        __exit__ = lambda self, *_: None
        starttls = lambda self, context: log.append("tls")
        login = lambda self, user, password: log.append((user, password))
        send_message = lambda self, m: log.append((m["To"], m["From"], m.get_content()))
    monkeypatch.setattr(account_api.smtplib, "SMTP", Smtp)
    monkeypatch.setattr(account_api, "SMTP", "smtp://oi%40fit.example:s%2Fenha@mail.example:587")
    monkeypatch.setattr(account_api, "SENDER", "FitRecipe <oi@fit.example>")
    account_api.send("ana@exemplo.com", "reset", "https://fit.example/entrar#reset=abc", "pt")
    assert log[:3] == [("mail.example", 587), "tls", ("oi@fit.example", "s/enha")]
    assert log[3][:2] == ("ana@exemplo.com", "FitRecipe <oi@fit.example>") and "#reset=abc" in log[3][2]
