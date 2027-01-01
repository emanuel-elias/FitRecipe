"""Entrada com Google, Facebook, LinkedIn e Apple: código de autorização trocado no servidor, sem nenhum script deles na página."""
import base64
import hashlib
import hmac
import json
import os
import time
from urllib.parse import urlencode

import httpx
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.asymmetric.utils import decode_dss_signature

GRAPH = "v25.0"
#: provedor: (nome, página de entrada, troca do código, permissões, variáveis de ambiente)
PROVIDERS = {
    "google": ("Google", "https://accounts.google.com/o/oauth2/v2/auth", "https://oauth2.googleapis.com/token", "openid email profile",
               ("GOOGLE_CLIENT_ID", "GOOGLE_CLIENT_SECRET")),
    "facebook": ("Facebook", f"https://www.facebook.com/{GRAPH}/dialog/oauth", f"https://graph.facebook.com/{GRAPH}/oauth/access_token", "public_profile,email",
                 ("FACEBOOK_APP_ID", "FACEBOOK_APP_SECRET")),
    "linkedin": ("LinkedIn", "https://www.linkedin.com/oauth/v2/authorization", "https://www.linkedin.com/oauth/v2/accessToken", "openid profile email",
                 ("LINKEDIN_CLIENT_ID", "LINKEDIN_CLIENT_SECRET")),
    "apple": ("Apple", "https://appleid.apple.com/auth/authorize", "https://appleid.apple.com/auth/token", "name email",
              ("APPLE_CLIENT_ID", "APPLE_TEAM_ID", "APPLE_KEY_ID", "APPLE_PRIVATE_KEY")),
}
ISSUERS = {"google": ("https://accounts.google.com", "accounts.google.com"), "apple": ("https://appleid.apple.com",)}


class SocialError(Exception):
    """O provedor recusou ou respondeu algo que não confere."""


def keys(provider):
    return [(os.environ.get(k) or "").strip() for k in PROVIDERS[provider][4]]


def ready(provider):
    return all(keys(provider))


def _b64(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _apple_secret():
    """A Apple não dá uma senha fixa: o servidor assina um JWT ES256 curto com a chave .p8."""
    client, team, kid, pem = keys("apple")
    now = int(time.time())
    parts = [{"alg": "ES256", "kid": kid}, {"iss": team, "iat": now, "exp": now + 600, "aud": "https://appleid.apple.com", "sub": client}]
    text = ".".join(_b64(json.dumps(p, separators=(",", ":")).encode()) for p in parts)
    key = serialization.load_pem_private_key(pem.replace("\\n", "\n").encode(), None)
    r, s = decode_dss_signature(key.sign(text.encode(), ec.ECDSA(hashes.SHA256())))
    return f"{text}.{_b64(r.to_bytes(32, 'big') + s.to_bytes(32, 'big'))}"


def _vault():
    """Cifra o refresh token da Apple com a própria chave .p8: só serve para revogar o acesso quando a conta é apagada."""
    return Fernet(base64.urlsafe_b64encode(hashlib.sha256(b"fitrecipe" + keys("apple")[3].encode()).digest()))


def authorize_url(provider, redirect, state, nonce, verifier):
    """Endereço da página de entrada do provedor."""
    _, page, _, scope, _ = PROVIDERS[provider]
    q = {"client_id": keys(provider)[0], "redirect_uri": redirect, "response_type": "code", "scope": scope, "state": state}
    if provider in ISSUERS:
        q["nonce"] = nonce
    if provider == "google":
        q |= {"code_challenge": _b64(hashlib.sha256(verifier.encode()).digest()), "code_challenge_method": "S256", "prompt": "select_account"}
    if provider == "apple":
        q["response_mode"] = "form_post"  # exigido quando se pede nome ou e-mail
    return f"{page}?{urlencode(q)}"


def _call(method, url, **kw):
    try:
        r = httpx.request(method, url, timeout=10, **kw)
        data = r.json()
    except (httpx.HTTPError, ValueError) as e:
        raise SocialError(type(e).__name__) from None
    if r.status_code >= 400 or not isinstance(data, dict):
        error = data.get("error") if isinstance(data, dict) else None
        raise SocialError(f"{r.status_code} {error if isinstance(error, str) else ''}")
    return data


def _claims(provider, token, nonce, client):
    """Lê o id_token. Ele vem direto do provedor por TLS, caso em que a especificação OpenID Connect dispensa conferir a assinatura.
    O resto é conferido: emissor, destinatário, validade e nonce."""
    try:
        body = token.split(".")[1]
        c = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
    except (AttributeError, IndexError, ValueError):
        raise SocialError("id_token") from None
    if c.get("iss") not in ISSUERS[provider] or c.get("aud") != client or float(c.get("exp") or 0) < time.time() - 60 or not hmac.compare_digest(str(c.get("nonce")), nonce):
        raise SocialError("id_token")
    return c


def identify(provider, code, redirect, nonce, verifier, user=None):
    """Troca o código por quem é a pessoa: subject, name, email, verified, trusted e secret."""
    _, _, url, _, _ = PROVIDERS[provider]
    client, secret = keys(provider)[0], _apple_secret() if provider == "apple" else keys(provider)[1]
    form = {"grant_type": "authorization_code", "code": code, "redirect_uri": redirect, "client_id": client, "client_secret": secret}
    if provider == "google":
        form["code_verifier"] = verifier
    got = _call("POST", url, data=form, headers={"Accept": "application/json"})
    kept = None
    if provider in ISSUERS:
        c = _claims(provider, got.get("id_token"), nonce, client)
        if provider == "apple":
            kept = got.get("refresh_token") and _vault().encrypt(got["refresh_token"].encode()).decode()
            c["name"] = _apple_name(user)
    elif provider == "linkedin":
        c = _call("GET", "https://api.linkedin.com/v2/userinfo", headers={"Authorization": f"Bearer {got.get('access_token')}"})
    else:
        token = str(got.get("access_token"))
        proof = hmac.new(secret.encode(), token.encode(), hashlib.sha256).hexdigest()
        c = _call("GET", f"https://graph.facebook.com/{GRAPH}/me", params={"fields": "id,name,email", "appsecret_proof": proof}, headers={"Authorization": f"Bearer {token}"})
        c["sub"] = c.get("id")
    if not c.get("sub"):
        raise SocialError("sem identificador")
    email, verified = c.get("email"), str(c.get("email_verified")).lower() == "true"
    # O Google só é autoridade sobre endereços do Gmail e do Workspace; num outro domínio o e-mail pode ter mudado de dono.
    trusted = bool(email and verified and (provider == "apple" or provider == "google" and (str(email).lower().endswith("@gmail.com") or c.get("hd"))))
    return {"subject": str(c["sub"]), "name": c.get("name"), "email": email, "verified": verified, "trusted": trusted, "secret": kept}


def _apple_name(user):
    """A Apple manda o nome só na primeira vez, num campo à parte do formulário."""
    try:
        n = json.loads(user or "{}").get("name") or {}
        return " ".join(str(n[k]) for k in ("firstName", "lastName") if n.get(k))
    except (ValueError, AttributeError, TypeError):
        return None


def revoke(links):
    """Ao apagar a conta, a Apple pede que o acesso seja revogado lá também. Devolve False se não deu."""
    for x in links:
        if x["provider"] != "apple":
            continue
        try:
            token = _vault().decrypt(x["secret"].encode()).decode()
            r = httpx.post("https://appleid.apple.com/auth/revoke", timeout=10, data={"client_id": keys("apple")[0], "client_secret": _apple_secret(), "token": token,
                                                                                     "token_type_hint": "refresh_token"})
            r.raise_for_status()
        except (httpx.HTTPError, InvalidToken, ValueError):
            return False
    return True
