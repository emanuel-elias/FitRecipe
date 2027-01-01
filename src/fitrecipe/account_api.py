"""Rotas de contas: /api/account, /api/admin/users e /auth."""
import logging
import os
import smtplib
import ssl
from email.message import EmailMessage
from functools import lru_cache
from typing import Literal
from urllib.parse import parse_qs, unquote, urlencode, urlsplit

from fastapi import APIRouter, BackgroundTasks, Depends, Query, Request
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, Field

from . import social
from .accounts import SESSION, AccountError, Accounts, clean_email
from .config import ROOT

log = logging.getLogger("uvicorn.error")
SITE = (os.environ.get("FIT_SITE_URL") or "").rstrip("/")
SMTP, SENDER = os.environ.get("FIT_SMTP_URL") or "", os.environ.get("FIT_MAIL_FROM") or ""
Lang = Literal["pt", "en"]
PAGES = {"login": ("/entrar", "/en/sign-in"), "account": ("/conta", "/en/account")}
TEXT = {
    "email_bad": ("Confira o e-mail: ele parece incompleto.", "Check the email address: it looks incomplete."),
    "email_taken": ("Já existe uma conta com este e-mail. Entre nela ou recupere a senha.", "An account with this email already exists. Sign in or reset the password."),
    "email_first": ("Cadastre um e-mail antes de criar a senha.", "Add an email address before creating a password."),
    "name_bad": ("Escreva seu nome.", "Enter your name."),
    "password_size": ("A senha precisa ter de 10 a 128 caracteres.", "The password must have 10 to 128 characters."),
    "password_weak": ("Essa senha é fácil de adivinhar. Tente juntar três ou quatro palavras.", "That password is easy to guess. Try joining three or four words."),
    "password_wrong": ("A senha atual não confere.", "The current password is not right."),
    "login_bad": ("E-mail ou senha não conferem.", "The email or password is not right."),
    "suspended": ("Esta conta está suspensa.", "This account is suspended."),
    "slow_down": ("Muitas tentativas. Espere alguns minutos e tente de novo.", "Too many attempts. Wait a few minutes and try again."),
    "missing": ("Conta não encontrada.", "Account not found."),
    "enter_again": ("Por segurança, saia e entre de novo antes de fazer isso.", "For your security, sign out and sign in again before doing this."),
    "link_bad": ("Este link já foi usado ou venceu. Peça outro.", "This link was already used or has expired. Ask for a new one."),
    "last_way": ("Este é seu único jeito de entrar. Crie uma senha antes de desligar.", "This is your only way to sign in. Create a password before disconnecting it."),
    "social_expired": ("A entrada demorou demais ou começou em outro navegador. Tente de novo.", "Signing in took too long or started in another browser. Try again."),
    "social_cancelled": ("Você cancelou a entrada. Nada foi criado.", "You cancelled signing in. Nothing was created."),
    "social_failed": ("Não deu para confirmar sua conta com esse serviço. Tente de novo ou use outro jeito.", "We could not confirm your account with that service. Try again or use another way."),
    "social_other": ("Essa conta já está ligada a outro cadastro.", "That account is already connected to another profile."),
    "social_twice": ("Você já ligou uma conta desse serviço.", "You already connected an account from that service."),
    "social_email": ("Já existe um cadastro com este e-mail. Entre nele do jeito de sempre e ligue esse serviço em Minha conta.",
                     "There is already a profile with this email. Sign in the usual way and connect this service in My account."),
    "sign_in": ("Entre na sua conta para continuar.", "Sign in to continue."),
    "forbidden": ("Só quem administra o site pode ver isto.", "Only site administrators can see this."),
    "yourself": ("Você não pode mudar seu próprio papel, se suspender nem se apagar por aqui.", "You cannot change your own role, suspend or delete yourself here."),
    "origin": ("Pedido recusado: ele veio de outro site.", "Request refused: it came from another site."),
    "no_mail": ("O envio de e-mail não está ligado neste site. Fale com quem o administra.", "Email is not set up on this site. Contact its administrator."),
}
MAIL = {
    "email": ("Confirme seu e-mail no FitRecipe", "Confirm your email on FitRecipe",
              "Abra este link para confirmar seu e-mail. Ele vale por 24 horas:\n\n{}\n\nSe não foi você, ignore esta mensagem.",
              "Open this link to confirm your email. It is valid for 24 hours:\n\n{}\n\nIf this was not you, ignore this message."),
    "reset": ("Crie uma senha nova no FitRecipe", "Create a new password on FitRecipe",
              "Abra este link para criar uma senha nova. Ele vale por 1 hora e só funciona uma vez:\n\n{}\n\nSe não foi você, ignore esta mensagem: sua senha continua a mesma.",
              "Open this link to create a new password. It is valid for 1 hour and works once:\n\n{}\n\nIf this was not you, ignore this message: your password stays the same."),
}


def say(code, lang):
    return TEXT[code][lang == "en"]


@lru_cache(1)
def accounts():
    return Accounts(os.environ.get("FIT_ACCOUNTS_DB") or ROOT / "data/accounts.db")


def mail_on():
    """Links de e-mail usam só o endereço configurado: o cabeçalho Host pode ser forjado."""
    return bool(SMTP and SENDER and SITE)


def send(to, kind, link, lang):
    """FIT_SMTP_URL: smtp://usuario:senha@servidor:587 (STARTTLS) ou smtps://usuario:senha@servidor:465."""
    u, m, en = urlsplit(SMTP), EmailMessage(), lang == "en"
    m["Subject"], m["From"], m["To"] = MAIL[kind][en], SENDER, to
    m.set_content(MAIL[kind][2 + en].format(link))
    try:
        safe = ssl.create_default_context()
        with (smtplib.SMTP_SSL(u.hostname, u.port or 465, timeout=15, context=safe) if u.scheme == "smtps" else smtplib.SMTP(u.hostname, u.port or 587, timeout=15)) as s:
            if u.scheme != "smtps" and u.hostname not in ("localhost", "127.0.0.1"):
                s.starttls(context=safe)
            if u.username:
                s.login(unquote(u.username), unquote(u.password or ""))
            s.send_message(m)
    except (OSError, smtplib.SMTPException) as e:
        log.error("e-mail não enviado: %s", type(e).__name__)


def link(kind, token, lang):
    """O código vai depois do #: não chega a registros de servidor nem ao site seguinte."""
    page = PAGES["login" if kind == "reset" else "account"][lang == "en"]
    return f"{SITE}{page}#{kind}={token}"


def secure(request):
    return SITE.startswith("https:") or request.url.scheme == "https"


def cookie_name(request):
    return "__Host-fit" if secure(request) else "fit_session"


def sign_in(request, response, uid):
    """Sessão nova a cada entrada; a que estava aberta neste navegador é encerrada."""
    if old := request.cookies.get(cookie_name(request)):
        accounts().close_session(old)
    response.set_cookie(cookie_name(request), accounts().open_session(uid), max_age=SESSION, httponly=True, secure=secure(request), samesite="lax", path="/")
    return response


def sign_out(request, response):
    response.delete_cookie(cookie_name(request), path="/", secure=secure(request), httponly=True, samesite="lax")
    return response


def own_site(request: Request):
    """Barra pedidos que mudam algo vindos de outro site, além do SameSite do cookie."""
    if request.method in ("GET", "HEAD"):
        return
    origin, fetched = request.headers.get("origin"), request.headers.get("sec-fetch-site")
    hosts = {request.headers.get("host"), urlsplit(SITE).netloc or None}
    if fetched not in (None, "same-origin", "none") or origin and urlsplit(origin).netloc not in hosts:
        raise AccountError("origin", 403)


def user(request: Request):
    u = accounts().session_user(request.cookies.get(cookie_name(request)))
    if not u:
        raise AccountError("sign_in", 401)
    return u


def admin(u=Depends(user)):
    if u["role"] != "admin":
        raise AccountError("forbidden", 403)
    return u


def ip(request):
    return request.client.host if request.client else "?"


api = APIRouter(dependencies=[Depends(own_site)])
mine, staff = "/api/account", "/api/admin/users"


class Name(BaseModel):
    name: str = Field(max_length=200)


class New(Name):
    email: str = Field(max_length=300)
    password: str = Field(max_length=200)


class Login(BaseModel):
    email: str = Field(max_length=300)
    password: str = Field(max_length=200)


class Email(BaseModel):
    email: str = Field(max_length=300)
    password: str | None = Field(None, max_length=200)


class Password(BaseModel):
    new: str = Field(max_length=200)
    password: str | None = Field(None, max_length=200)


class Token(BaseModel):
    token: str = Field(max_length=100)


class Reset(Token):
    new: str = Field(max_length=200)


class Proof(BaseModel):
    password: str | None = Field(None, max_length=200)


class Slugs(BaseModel):
    slugs: list[str] = Field(max_length=500)


class Invite(Name):
    email: str = Field(max_length=300)
    role: Literal["user", "admin"] = "user"


class Manage(BaseModel):
    name: str | None = Field(None, max_length=200)
    role: Literal["user", "admin"] | None = None
    active: bool | None = None


def ask_confirm(jobs, uid, email, lang):
    jobs.add_task(send, email, "email", link("email", accounts().make_token(uid, "email", 24, email), lang), lang)


@api.get(mine)
def me(request: Request):
    """Quem está neste navegador (ou `null`) e os jeitos de entrar que o site oferece."""
    u = accounts().session_user(request.cookies.get(cookie_name(request)))
    # No computador de quem desenvolve, os serviços sem chave aparecem desligados; num site publicado eles somem.
    ways = [{"id": k, "label": v[0], "ready": social.ready(k)} for k, v in social.PROVIDERS.items() if social.ready(k) or not SITE]
    return {"user": u and accounts().profile(u["id"]), "ways": ways, "mail": mail_on()}


@api.post(mine, status_code=201)
def register(body: New, request: Request, jobs: BackgroundTasks, lang: Lang = "pt"):
    """Cria a conta e já entra nela."""
    accounts().limit((f"new {ip(request)}", 10, 3600))
    uid = accounts().register(body.name, body.email, body.password)
    p = accounts().profile(uid)
    if mail_on():
        ask_confirm(jobs, uid, p["email"], lang)
    return sign_in(request, JSONResponse({"user": p}, 201, background=jobs), uid)


@api.post(mine + "/login")
def login(body: Login, request: Request):
    who = body.email.strip().lower()
    accounts().limit((f"in {ip(request)} {who}", 8, 900), (f"in {ip(request)}", 40, 900), (f"in {who}", 100, 3600))
    uid = accounts().login(who, body.password)
    return sign_in(request, JSONResponse({"user": accounts().profile(uid)}), uid)


@api.post(mine + "/logout")
def logout(request: Request, everywhere: bool = False):
    """Sai deste aparelho ou, com `everywhere=true`, de todos."""
    token = request.cookies.get(cookie_name(request))
    if token:
        if everywhere and (u := accounts().session_user(token)):
            accounts().close_all(u["id"])
        accounts().close_session(token)
    return sign_out(request, JSONResponse({"ok": True}))


@api.patch(mine)
def rename(body: Name, u=Depends(user)):
    accounts().rename(u["id"], body.name)
    return {"user": accounts().profile(u["id"])}


@api.put(mine + "/email")
def change_email(body: Email, request: Request, jobs: BackgroundTasks, lang: Lang = "pt", u=Depends(user)):
    """Com envio de e-mail ligado, o endereço novo só vale depois de confirmado."""
    accounts().limit((f"mail {u['id']}", 8, 3600))
    accounts().confirm_owner(u["id"], request.cookies[cookie_name(request)], body.password)
    email = clean_email(body.email)
    if (other := accounts().find(email)) and other != u["id"]:
        raise AccountError("email_taken", 409)
    if mail_on():
        ask_confirm(jobs, u["id"], email, lang)
    else:
        accounts().set_email(u["id"], email)
    return {"user": accounts().profile(u["id"]), "sent": mail_on()}


@api.post(mine + "/email/confirm")
def confirm_email(body: Token, u=Depends(user)):
    """Só vale na conta aberta: abrir o link sem querer não confirma um cadastro feito por outra pessoa."""
    accounts().confirm_email(body.token, u["id"])
    return {"ok": True}


@api.put(mine + "/password")
def change_password(body: Password, request: Request, u=Depends(user)):
    """Cria ou troca a senha e sai dos outros aparelhos."""
    token = request.cookies[cookie_name(request)]
    accounts().limit((f"pass {u['id']}", 8, 900))
    accounts().confirm_owner(u["id"], token, body.password)
    accounts().set_password(u["id"], body.new, token)
    return {"user": accounts().profile(u["id"])}


@api.post(mine + "/password/forgot")
def forgot(body: Email, request: Request, jobs: BackgroundTasks, lang: Lang = "pt"):
    """A resposta é a mesma com ou sem cadastro."""
    if not mail_on():
        raise AccountError("no_mail", 503)
    who = body.email.strip().lower()
    accounts().limit((f"forgot {ip(request)}", 10, 3600), (f"forgot {who}", 4, 3600))
    if uid := accounts().find(who):
        jobs.add_task(send, who, "reset", link("reset", accounts().make_token(uid, "reset", 1, who), lang), lang)
    return {"ok": True}


@api.post(mine + "/password/reset")
def reset(body: Reset, request: Request):
    uid = accounts().reset_password(body.token, body.new)
    return sign_in(request, JSONResponse({"user": accounts().profile(uid)}), uid)


@api.delete(mine + "/links/{provider}")
def unlink(provider: str, request: Request, jobs: BackgroundTasks, u=Depends(user)):
    """Desliga uma conta social."""
    jobs.add_task(social.revoke, accounts().unlink(u["id"], provider))
    return {"user": accounts().profile(u["id"])}


@api.get(mine + "/export")
def export(u=Depends(user)):
    """Cópia dos dados da conta."""
    return JSONResponse(accounts().export(u["id"]), headers={"Content-Disposition": 'attachment; filename="fitrecipe-meus-dados.json"'})


@api.post(mine + "/delete")
def remove(body: Proof, request: Request, u=Depends(user)):
    """Apaga a conta e tudo o que está ligado a ela, na hora."""
    accounts().limit((f"del {u['id']}", 8, 900))
    accounts().confirm_owner(u["id"], request.cookies[cookie_name(request)], body.password)
    if not social.revoke(accounts().delete(u["id"])):
        log.warning("conta apagada, mas a Apple não confirmou a revogação do acesso")
    return sign_out(request, JSONResponse({"ok": True}))


@api.get(mine + "/saved")
def saved(u=Depends(user)):
    return {"slugs": accounts().saved(u["id"])}


@api.post(mine + "/saved")
def save(body: Slugs, u=Depends(user)):
    """Junta receitas às salvas da conta, da mais antiga para a mais nova."""
    accounts().save(u["id"], [s for s in body.slugs if 0 < len(s) <= 200])
    return {"slugs": accounts().saved(u["id"])}


@api.delete(mine + "/saved/{slug}")
def unsave(slug: str, u=Depends(user)):
    accounts().unsave(u["id"], slug)
    return {"slugs": accounts().saved(u["id"])}


@api.get(staff)
def list_users(q: str = Query("", max_length=100), page: int = Query(1, ge=1, le=100000), _=Depends(admin)):
    """Usuários por nome ou e-mail, do mais novo para o mais antigo."""
    return accounts().users(q, page)


@api.post(staff, status_code=201)
def create_user(body: Invite, request: Request, jobs: BackgroundTasks, lang: Lang = "pt", _=Depends(admin)):
    """Cadastra alguém. A pessoa cria a própria senha por um link de 72 horas, enviado por e-mail ou, sem envio, devolvido aqui."""
    uid = accounts().create(body.name, body.email, body.role)
    email = accounts().profile(uid)["email"]
    url = link("reset", accounts().make_token(uid, "reset", 72, email), lang)
    if mail_on():
        jobs.add_task(send, email, "reset", url, lang)
    return {"id": uid, "link": None if mail_on() else url if SITE else str(request.base_url).rstrip("/") + url}


@api.patch(staff + "/{uid}")
def manage_user(uid: str, body: Manage, u=Depends(admin)):
    if uid == u["id"] and (body.role is not None or body.active is not None):
        raise AccountError("yourself", 409)
    accounts().manage(uid, body.name, body.role, body.active)
    return {"ok": True}


@api.delete(staff + "/{uid}")
def delete_user(uid: str, jobs: BackgroundTasks, u=Depends(admin)):
    if uid == u["id"]:
        raise AccountError("yourself", 409)
    accounts().profile(uid)
    jobs.add_task(social.revoke, accounts().delete(uid))
    return {"ok": True}


auth = APIRouter(include_in_schema=False)


def local(path):
    """Só volta para uma página deste site."""
    return path if path.startswith("/") and not path.startswith(("//", "/\\", "/auth")) and path.isprintable() else "/"


def callback(request, provider):
    return f"{SITE or str(request.base_url).rstrip('/')}/auth/{provider}/callback"


def back(code, lang, linking=False):
    return RedirectResponse(PAGES["account" if linking else "login"][lang == "en"] + "?" + urlencode({"erro": code}), 303)


@auth.get("/auth/{provider}")
def social_start(provider: str, request: Request, next: str = Query("/", max_length=500), lang: Lang = "pt", link: bool = False):
    """Leva à página do provedor. Com `link`, liga o serviço à conta já aberta."""
    if provider not in social.PROVIDERS or not social.ready(provider):
        return back("social_failed", lang)
    u = accounts().session_user(request.cookies.get(cookie_name(request))) if link else None
    if link and not u:
        return back("sign_in", lang)
    try:
        accounts().limit((f"social {ip(request)}", 60, 900))
    except AccountError as e:
        return back(e.code, lang)
    state, browser, nonce, verifier = accounts().start_flow(provider, local(next), lang, u and u["id"])
    r = RedirectResponse(social.authorize_url(provider, callback(request, provider), state, nonce, verifier), 303)
    # A Apple volta com um POST vindo do site dela, e só SameSite=None acompanha esse pedido.
    apple = provider == "apple"
    r.set_cookie("fit_flow", browser, max_age=600, httponly=True, secure=apple or secure(request), samesite="none" if apple else "lax", path="/auth")
    return r


def finish(provider, request, data):
    lang, flow = "pt", None
    try:
        if provider not in social.PROVIDERS:
            raise AccountError("social_failed")
        flow = accounts().end_flow(provider, data.get("state", "")[:200], request.cookies.get("fit_flow"))
        lang = flow["lang"]
        if data.get("error") or not data.get("code"):
            raise AccountError("social_cancelled")
        who = social.identify(provider, data["code"], callback(request, provider), flow["nonce"], flow["verifier"], data.get("user"))
        uid = accounts().social(provider, who, flow["user_id"])
        r = RedirectResponse(flow["next"], 303)
        if not flow["user_id"]:
            sign_in(request, r, uid)
    except AccountError as e:
        r = back(e.code, lang, bool(flow and flow["user_id"]))
    except social.SocialError as e:
        log.warning("entrada com %s recusada: %s", provider, e)
        r = back("social_failed", lang, bool(flow and flow["user_id"]))
    apple = provider == "apple"
    r.delete_cookie("fit_flow", path="/auth", secure=apple or secure(request), httponly=True, samesite="none" if apple else "lax")
    return r


@auth.get("/auth/{provider}/callback")
def social_back(provider: str, request: Request):
    return finish(provider, request, dict(request.query_params))


async def _form(request: Request):
    body = b""
    async for part in request.stream():
        body += part
        if len(body) > 20000:
            return {}
    return {k: v[0] for k, v in parse_qs(body.decode("utf-8", "replace")).items()}


@auth.post("/auth/{provider}/callback")
def social_back_apple(provider: str, request: Request, data=Depends(_form)):
    return finish(provider, request, data)


async def refused(request, e):
    lang = "en" if request.query_params.get("lang") == "en" else "pt"
    return JSONResponse({"detail": say(e.code, lang), "code": e.code}, e.status)
