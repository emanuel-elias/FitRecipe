"""API e site. Rodar: fitrecipe serve"""
import hashlib
import html
import json
import logging
import mimetypes
import os
import secrets
import sqlite3
import time
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
from queue import SimpleQueue
from threading import Lock, Thread
from typing import Literal

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import account_api
from .config import CACHE, DB, DEFAULT_PROFILE
from .index import Store
from .pipeline import build
from .router import ModelError

mimetypes.add_type("application/manifest+json", ".webmanifest")
UI = Path(__file__).parent / "ui"
PHOTOS = DB.parent / "photos"
PER_HOUR = int(os.environ.get("FIT_AI_PER_HOUR") or 30)
SITE = (os.environ.get("FIT_SITE_URL") or "").rstrip("/")
log = logging.getLogger("uvicorn.error")
Lang = Literal["pt", "en"]
Num = float | None
_lock, _salt = Lock(), secrets.token_hex(8)
TEXT = {
    "no_db": ("O banco de receitas não foi encontrado. Rode: python scripts/build_db.py", "The recipe database was not found. Run: python scripts/build_db.py"),
    "limit": ("Você chegou ao limite de perguntas por hora. Volte daqui a pouco.", "You have reached the hourly question limit. Come back in a little while."),
    "missing": ("Receita não encontrada.", "Recipe not found."),
    "down": ("A IA está fora do ar agora. A busca com filtros continua funcionando.", "The AI is offline right now. Search and filters still work."),
    "error": ("Algo deu errado. Tente de novo.", "Something went wrong. Try again."),
    "title": ("FitRecipe: receitas fitness com calorias e macros", "FitRecipe: fitness recipes with calories and macros"),
    "about": ("Busque receitas fitness do mundo todo por proteína, calorias e macros, e converse com a receita que escolher.",
              "Search fitness recipes from all over the world by protein, calories and macros, and chat with the one you pick."),
}


def t(key, lang):
    return TEXT[key][lang == "en"]


@lru_cache(1)
def store():
    if not any(DB.with_name(DB.name + x).is_file() for x in ("", ".xz", ".gz")):
        raise HTTPException(503, " / ".join(TEXT["no_db"]))
    return Store(DB)


@lru_cache(1)
def _pipeline():
    return build(DEFAULT_PROFILE, store())


def pipeline():
    with _lock:
        return _pipeline()


@asynccontextmanager
async def lifespan(_app):
    """Abre o acervo e carrega o modelo local antes da primeira visita."""
    try:
        store()
        Thread(target=lambda: pipeline().router.warm(), daemon=True).start()
    except HTTPException as e:
        log.error(e.detail)
    yield


app = FastAPI(title="FitRecipe", version="5.1.0", lifespan=lifespan, docs_url="/api/docs", redoc_url=None, openapi_url="/api/openapi.json")
app.include_router(account_api.api)
app.include_router(account_api.auth)
app.add_exception_handler(account_api.AccountError, account_api.refused)
app.add_middleware(GZipMiddleware, minimum_size=800, compresslevel=5)


@app.middleware("http")
async def headers(request, call_next):
    r = await call_next(request)
    h = r.headers
    h["X-Content-Type-Options"], h["Referrer-Policy"], h["X-Frame-Options"] = "nosniff", "strict-origin-when-cross-origin", "DENY"
    if not request.url.path.startswith("/api/docs"):
        h["Content-Security-Policy"] = ("default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; "
                                        "base-uri 'self'; frame-ancestors 'none'; form-action 'self'")
    if request.url.path.startswith(("/api/account", "/api/admin", "/auth/")):  # dados de pessoas nunca ficam em cache
        h["Cache-Control"] = "no-store"
    if request.url.path == "/sw.js":  # o navegador precisa ver a versão nova do app assim que ela sai
        h["Cache-Control"] = "no-cache"
    if request.url.path.startswith("/photos/") and r.status_code < 400:
        h["Cache-Control"] = "public, max-age=2592000"
    return r


def fast(request, data):
    """JSON compacto com ETag: uma página já vista volta do navegador sem baixar de novo."""
    body = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    tag = f'W/"{hashlib.blake2b(body, digest_size=8).hexdigest()}"'
    head = {"ETag": tag, "Cache-Control": "public, max-age=300"}
    return Response(status_code=304, headers=head) if request.headers.get("if-none-match") == tag else Response(body, media_type="application/json", headers=head)


def spend(request: Request, lang):
    """Num site público, cada pergunta à IA custa: há um limite por hora e por endereço, guardado só como código embaralhado."""
    who = hashlib.blake2b(f"{_salt_shared()}{request.client.host if request.client else '?'}".encode(), digest_size=12).hexdigest()
    now = time.time()
    with _lock, sqlite3.connect(CACHE / "limits.sqlite", timeout=10) as c:
        c.execute("CREATE TABLE IF NOT EXISTS hit(who TEXT, at REAL)")
        c.execute("DELETE FROM hit WHERE at < ?", (now - 3600,))
        if c.execute("SELECT count(*) FROM hit WHERE who=?", (who,)).fetchone()[0] >= PER_HOUR:
            raise HTTPException(429, t("limit", lang))
        c.execute("INSERT INTO hit VALUES(?,?)", (who, now))


@lru_cache(1)
def _salt_shared():
    """O mesmo sal para todos os processos do servidor."""
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / "salt"
    try:
        with open(path, "x") as f:
            f.write(_salt)
    except FileExistsError:
        pass
    return path.read_text() or _salt


def stream(job, lang):
    """Server-sent events: {"step"}, {"found"}, {"text"} a cada frase, {"replace"}, e no fim {"result"} ou {"error"}."""
    events = SimpleQueue()

    def work():
        try:
            r = job(events.put)
            for note in r.notes:
                log.info("IA: %s", note)
            events.put({"result": r.dict()})
        except (ModelError, ValueError) as e:
            log.warning("IA indisponível: %s", e)
            events.put({"error": t("down", lang)})
        except Exception:
            log.exception("falha na pergunta")
            events.put({"error": t("error", lang)})
        events.put(None)

    def lines():
        Thread(target=work, daemon=True).start()
        while (event := events.get()) is not None:
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

    return StreamingResponse(lines(), media_type="text/event-stream", headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})


@app.exception_handler(sqlite3.Error)
async def db_error(_request, e):
    log.error("banco: %s", e)
    return JSONResponse({"detail": " / ".join(TEXT["error"])}, 500)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/ready")
async def ready():
    return {"status": "ok", "recipes": store().n, "profile": DEFAULT_PROFILE}


@app.get("/api/stats")
async def stats(request: Request, lang: Lang = "pt"):
    return fast(request, {**store().stats(lang), "profile": DEFAULT_PROFILE, "ai": DEFAULT_PROFILE != "offline"})


@app.get("/api/search")
async def search(request: Request, q: str = Query("", max_length=300), tag: list[str] = Query([]), protein: list[str] = Query([]), cuisine: list[str] = Query([]),
                 kcal_max: Num = None, protein_min: Num = None, fat_max: Num = None, carbs_max: Num = None, minutes_max: Num = None, sort: str | None = None,
                 page: int = Query(1, ge=1, le=1000), size: int = Query(24, ge=1, le=48), lang: Lang = "pt"):
    """Busca e filtros. `protein`, `cuisine` e `tag` aceitam vários valores; os ids estão em /api/stats."""
    return fast(request, store().search(q, tag, protein, cuisine, dict(kcal_max=kcal_max, protein_min=protein_min, fat_max=fat_max, carbs_max=carbs_max,
                                                                       minutes_max=minutes_max), sort, page, size, lang))


@app.get("/api/cards")
async def cards(request: Request, slug: list[str] = Query([], max_length=200), lang: Lang = "pt"):
    """Cartões das receitas salvas no aparelho, pelo endereço de cada uma."""
    return fast(request, {"results": store().saved(slug[:200], lang)})


def recipe_or_404(slug, lang):
    r = store().get(slug, lang)
    if not r:
        raise HTTPException(404, t("missing", lang))
    return r


@app.get("/api/recipes/{slug}")
async def recipe(request: Request, slug: str, lang: Lang = "pt"):
    """Receita completa, no idioma pedido, com a nutrição por porção, a fonte e as parecidas."""
    return fast(request, recipe_or_404(slug, lang))


class Msg(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class Ask(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    lang: Lang = "pt"


class Chat(Ask):
    question: str = Field(min_length=2, max_length=500)
    history: list[Msg] = Field(default=[], max_length=20)


@app.post("/api/ask")
def ask(body: Ask, request: Request):
    """Busca com IA, transmitida ao vivo."""
    store()
    spend(request, body.lang)
    return stream(lambda put: pipeline().ask(body.question, body.lang, put), body.lang)


@app.post("/api/recipes/{slug}/chat")
def chat(slug: str, body: Chat, request: Request):
    """Conversa com uma receita, transmitida ao vivo."""
    r = recipe_or_404(slug, body.lang)
    spend(request, body.lang)
    return stream(lambda put: pipeline().chat(r, [m.model_dump() for m in body.history], body.question, body.lang, put), body.lang)


PATHS = {"home": ("/", "/en"), "search": ("/buscar", "/en/search"), "recipe": ("/receita/", "/en/recipe/"),
         "world": ("/paises", "/en/countries"), "saved": ("/salvas", "/en/saved"), "ai": ("/ia", "/en/ai"),
         "login": account_api.PAGES["login"], "account": account_api.PAGES["account"], "admin": ("/admin", "/en/admin"), "ease": ("/acessibilidade", "/en/accessibility")}


@lru_cache(1)
def _template():
    return (UI / "index.html").read_text(encoding="utf-8")


def page(request, lang, kind, slug="", title=None, about=None, picture=None, data=None, status=200):
    """A mesma página para todas as rotas, com título, descrição e dados que buscadores e redes sociais leem."""
    site = SITE or str(request.base_url).rstrip("/")
    here, e = [site + p + slug for p in PATHS[kind]], lambda s: html.escape(str(s), quote=True)
    title, about = title or t("title", lang), about or t("about", lang)
    head = [f"<title>{e(title)}</title>", f'<meta name="description" content="{e(about)}">', f'<link rel="canonical" href="{e(here[lang == "en"])}">',
            f'<link rel="alternate" hreflang="pt-BR" href="{e(here[0])}">', f'<link rel="alternate" hreflang="en" href="{e(here[1])}">',
            f'<meta property="og:title" content="{e(title)}">', f'<meta property="og:description" content="{e(about)}">', '<meta property="og:type" content="website">']
    if picture:
        head.append(f'<meta property="og:image" content="{e(site + picture)}">')
    if data:
        head.append('<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("<", "\\u003c") + "</script>")
    head.append(f'<link rel="manifest" href="/manifest.{lang}.webmanifest">')
    body = _template().replace('lang="pt-BR"', 'lang="en"' if lang == "en" else 'lang="pt-BR"', 1).replace("<!--head-->", "\n".join(head), 1)
    return HTMLResponse(body, status, headers={"Cache-Control": "no-cache"})


@app.get("/", include_in_schema=False)
@app.get("/en", include_in_schema=False)
async def home_page(request: Request):
    return page(request, "en" if request.url.path == "/en" else "pt", "home")


@app.get("/buscar", include_in_schema=False)
@app.get("/en/search", include_in_schema=False)
async def search_page(request: Request):
    return page(request, "en" if request.url.path.startswith("/en") else "pt", "search")


@app.get("/paises", include_in_schema=False)
@app.get("/en/countries", include_in_schema=False)
@app.get("/salvas", include_in_schema=False)
@app.get("/en/saved", include_in_schema=False)
@app.get("/ia", include_in_schema=False)
@app.get("/en/ai", include_in_schema=False)
@app.get("/acessibilidade", include_in_schema=False)
@app.get("/en/accessibility", include_in_schema=False)
@app.get("/entrar", include_in_schema=False)
@app.get("/en/sign-in", include_in_schema=False)
@app.get("/conta", include_in_schema=False)
@app.get("/en/account", include_in_schema=False)
@app.get("/admin", include_in_schema=False)
@app.get("/en/admin", include_in_schema=False)
async def app_page(request: Request):
    here = request.url.path
    return page(request, "en" if here.startswith("/en") else "pt", next(k for k, v in PATHS.items() if here in v))


@app.get("/receita/{slug}", include_in_schema=False)
@app.get("/en/recipe/{slug}", include_in_schema=False)
async def recipe_page(request: Request, slug: str):
    lang = "en" if request.url.path.startswith("/en") else "pt"
    r = store().get(slug, lang)
    if not r:
        return page(request, lang, "recipe", "", t("missing", lang), status=404)
    g = lambda k: f"{r[k]:.0f} g"
    about = (f"{r['kcal']:.0f} kcal, {g('protein')} protein, {g('carbs')} carbs and {g('fat')} fat per serving. Serves {r['servings']:g}." if lang == "en" else
             f"{r['kcal']:.0f} kcal, {g('protein')} de proteína, {g('carbs')} de carboidrato e {g('fat')} de gordura por porção. Serve {r['servings']:g}.")
    data = {"@context": "https://schema.org", "@type": "Recipe", "name": r["title"], "recipeYield": f"{r['servings']:g}", "recipeIngredient": r["ingredients"],
            "recipeCategory": r["category"], "recipeCuisine": r["cuisine"] or None, "author": {"@type": "Organization", "name": r["author"] or r["source"]},
            "isBasedOn": r["url"], "nutrition": {"@type": "NutritionInformation", "calories": f"{r['kcal']:.0f} kcal", "proteinContent": g("protein"),
                                                "carbohydrateContent": g("carbs"), "fatContent": g("fat")}}
    if r["steps"]:
        data["recipeInstructions"] = [{"@type": "HowToStep", "text": s} for s in r["steps"]]
    if r["minutes"]:
        data["totalTime"] = f"PT{r['minutes']}M"
    return page(request, lang, "recipe", slug, f"{r['title']} | FitRecipe", about, r["photo"] and r["photo"]["src"], {k: v for k, v in data.items() if v})


@app.get("/robots.txt", include_in_schema=False)
async def robots(request: Request):
    return PlainTextResponse(f"User-agent: *\nDisallow: /api/\nDisallow: /auth/\nDisallow: /admin\nDisallow: /en/admin\nSitemap: {SITE or str(request.base_url).rstrip('/')}/sitemap.xml\n")


@app.get("/sitemap.xml", include_in_schema=False)
async def sitemap(request: Request):
    """As receitas com passo a passo completo, que são as que têm conteúdo próprio para um buscador."""
    site = SITE or str(request.base_url).rstrip("/")
    slugs = [s for (s,) in store().db.execute("SELECT slug FROM recipes WHERE steps_en != '[]' LIMIT 20000")]
    urls = "".join(f"<url><loc>{html.escape(site + p)}</loc></url>" for p in [*PATHS["home"], *(b + s for s in slugs for b in PATHS["recipe"])])
    return Response(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>', media_type="application/xml")


app.mount("/photos", StaticFiles(directory=PHOTOS, check_dir=False), name="photos")
app.mount("/", StaticFiles(directory=UI), name="ui")
