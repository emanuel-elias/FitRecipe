import argparse
import sys

from . import evals, index
from .config import CACHE, DB, DEFAULT_PROFILE, load_config
from .pipeline import build
from .router import ModelError, Router


def main():
    p = argparse.ArgumentParser(prog="fitrecipe", description="Busca e conversa com receitas fitness")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("serve", help="site e API")
    s.add_argument("--host", default="127.0.0.1")
    s.add_argument("--port", type=int, default=8000)
    s.add_argument("--workers", type=int, default=1, help="processos; use 1 por núcleo num servidor movimentado")
    s.add_argument("--proxy-headers", action="store_true", help="atrás de um proxy seu (nginx, Caddy): lê o endereço real de cada pessoa")
    a = sub.add_parser("ask", help="uma pergunta pelo terminal")
    a.add_argument("question")
    a.add_argument("--lang", choices=("pt", "en"), default="pt")
    e = sub.add_parser("embed", help="cria os vetores da busca por sentido")
    v = sub.add_parser("eval", help="mede a qualidade")
    v.add_argument("--min-accuracy", type=float, default=0)
    for c in (a, e, v):
        c.add_argument("--profile", default=DEFAULT_PROFILE)
    sub.add_parser("models", help="lista os modelos e se estão prontos")
    u = sub.add_parser("users", help="contas: lista, dá ou tira o papel de administrador, cria link de senha")
    u.add_argument("action", choices=("list", "admin", "user", "link"))
    u.add_argument("email", nargs="?")
    args = p.parse_args()
    try:
        sys.exit(globals()[f"cmd_{args.cmd}"](args))
    except (ModelError, ValueError) as err:
        sys.exit(f"erro: {err}")


def cmd_serve(args):
    import uvicorn
    uvicorn.run("fitrecipe.api:app", host=args.host, port=args.port, workers=args.workers, proxy_headers=args.proxy_headers,
                forwarded_allow_ips="*" if args.proxy_headers else None)


def cmd_ask(args):
    def show(event):
        if text := event.get("text") or event.get("replace"):
            print(text, end="", flush=True)
    r = build(args.profile).ask(args.question, args.lang, show)
    print("\n")
    for i, x in enumerate(r.recipes[:4], 1):
        print(f" [{i}] {x['title']}: {x['kcal']:.0f} kcal, {x['protein']:.0f} g")
    for c in r.calls:
        first = f"{c.first_token:7.3f}s" if c.first_token is not None else " " * 8
        print(f"   {c.role:<9} {c.model:<34} {first} {c.seconds:7.3f}s {'ok' if c.ok else 'FALHOU ' + c.error}")
    for note in r.notes:
        print("   " + note)


def cmd_embed(args):
    config = load_config()
    profile = config.profile(args.profile)
    if not profile.embeddings:
        raise ValueError(f"o perfil {profile.name} não tem modelo de embeddings")
    m = index.Meaning(CACHE, profile.embeddings, Router(config, profile).embed)
    n = m.sync(index.Store(DB), lambda d, t: print(f"\r{d}/{t}", end="", file=sys.stderr))
    print(f"\n{n} receitas novas")


def cmd_eval(args):
    return evals.main(args.profile, args.min_accuracy)


def cmd_users(args):
    from .account_api import accounts, link
    a = accounts()
    if args.action == "list":
        page = 1
        while rows := a.users(page=page)["users"]:
            for u in rows:
                print(f"{u['email'] or '(sem e-mail)':<40}{u['role']:<7}{'ativa' if u['active'] else 'suspensa':<10}{u['name']}")
            page += 1
        return
    uid = args.email and a.find(args.email)
    if not uid:
        raise ValueError("não há conta com esse e-mail; a pessoa precisa se cadastrar no site primeiro")
    if args.action == "link":
        print(link("reset", a.make_token(uid, "reset", 1, args.email.strip().lower()), "pt"))
        return
    a.manage(uid, role=args.action)
    print(f"{args.email}: {args.action}")


def cmd_models(_args):
    config = load_config()
    for profile in config.profiles.values():
        router = Router(config, profile)
        print(f"\n{profile.name}: {profile.description}")
        for role, ladder in {**profile.ladders, **({"embeddings": [profile.embeddings]} if profile.embeddings else {})}.items():
            for ref in ladder:
                print(f"   {role:<11}{ref:<46}{router.available(ref)}")


if __name__ == "__main__":
    main()
