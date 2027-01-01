"""Gera o português e o inglês de todas as receitas, sem serviço externo, com os modelos abertos do Firefox Translations (MPL 2.0).

Uso: python scripts/translate.py   (precisa de Node 20+; baixa ~35 MB por par de idiomas na primeira vez)
Lê data/normalized/*.jsonl, grava data/normalized/mt.sqlite com cada frase já traduzida. Pode ser interrompido e continuar."""
import contextlib, functools, gzip, hashlib, http.server, json, os, re, sqlite3, subprocess, sys, tempfile, threading, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from fitrecipe.nutrition import norm  # noqa: E402
from ingredients_pt import ingredient_pt  # noqa: E402
from kitchen_words import prepare  # noqa: E402
from titles_pt import title_any  # noqa: E402

WORK, CACHE = ROOT / "scripts/mt", ROOT / "data/normalized/mt.sqlite"
MODELS = "https://storage.googleapis.com/moz-fx-translations-data--303e-prod-translations-data"
PARTS = {"lexicalShortlist": "lex", "model": "model", "vocab": "vocab", "srcVocab": "srcvocab", "trgVocab": "trgvocab"}

# O que o modelo erra sempre, por ler a palavra fora da cozinha: (se o original tem isto, troque aquilo por isto).
FIX = [(r"\bturkey\b", r"\bTurquia\b", "peru"), (r"\bturkey\b", r"\bda peru\b", "de peru"), (r"\bdate", r"\bdatas?\b", "tâmaras"), (r"\bstir[- ]?fr", r"\b(?:mexer fritar|agitar fritar|fritar com agitação|mexa fritar)\b", "refogado"),
       (r"\bclove", r"\bdentes de (?=canela|noz)", "cravos de "), (r"\bmince", r"\bpicada de (?:carne)\b", "carne moída"), (r"\bsquash\b", r"\b(?:squash|esmagar)\b", "abóbora"),
       (r"\bbell pepper", r"\bpimentas? (?:de sino|do sino|bell)\b", "pimentão"), (r"\bcrock ?-?pot", r"\b(?:crock ?-?pot|pote de barro|panela de barro)\b", "panela elétrica lenta"),
       (r"\bslow[- ]cooker", r"\b(?:fogão lento|cozedor lento)\b", "panela elétrica lenta"), (r"\bground (?:beef|turkey|pork|chicken|lamb)", r"\bterra\b", "moída"),
       (r"\bdip\b", r"\b(?:mergulho|mergulhe)\b", "pastinha"), (r"\bwraps?\b", r"\b(?:envoltórios?|embrulhos?|envoltórias)\b", "wrap"), (r"\bcasserole", r"\bcaçarola\b", "assado de forno"),
       (r"\bsteak", r"\bbifes?\b", "bife"), (r"\bchili\b", r"\bPimentão\b(?! )", "Chili"),
       (r"\b(?:pounds?|lbs?)\b(?!.*\bkilos?)", r"\bquilos?\b", "libras"), (r"\bgarlic clove|clove garlic", r"\balhos? de cravo\b", "dente de alho"), (r"\bclove.* of garlic", r"\bcravos? de alho\b", "dente de alho"),
       (r"\bcollard", r"\b(?:verduras|folhas) de colarinho\b", "couve"), (r"\bstock\b", r"\bestoque\b", "caldo"), (r"\ball[- ]purpose", r"\bfarinha (?:para todos os fins|de uso geral|multiuso)\b", "farinha de trigo"),
       (r"\bbuttermilk", r"\b(?:manteiga de leite|soro de leite coalhado)\b", "leitelho"), (r"\bbroth cubes?|stock cubes?", r"\bcubos? de estoque\b", "cubos de caldo"), (r"\bsticks?\b.*\bbutter", r"\bvaras?\b", "tablete de"),
       (r"\bpepper", r"\bsinos? de pimenta\b", "pimentão"), (r"\bin\)", r"(?<=\d) em\)", " pol.)"), (r"\bbreakfast bacon", r"\bcafé da manhã bacon\b", "bacon"), (r"\b1 clove", r"\b1 dentes\b", "1 dente"),
       (r"\bsalad oil", r"\bóleo de salada\b", "óleo vegetal"), (r"\bpepper from the mill", r"\bpimenta do moinho\b", "pimenta moída na hora"), (r"\bsome\b", r"^alguma? ", "um pouco de ")]
GLUED = {"1⁄2": "½", "1⁄3": "⅓", "2⁄3": "⅔", "1⁄4": "¼", "3⁄4": "¾", "1⁄8": "⅛", "3⁄8": "⅜", "5⁄8": "⅝", "7⁄8": "⅞"}


def fractions(text):
    """'11⁄2 xícara' (1 e meia, colado pelo tradutor) -> '1½ xícara'."""
    return re.sub(r"[1-7]⁄[2348]", lambda m: GLUED.get(m[0], m[0]), text)


def models(pairs):
    """Baixa os modelos que faltam e monta o índice que o tradutor lê."""
    catalog = json.load(urllib.request.urlopen(f"{MODELS}/db/models.json"))["models"]
    registry = {}
    for a, b in pairs:
        folder, files = WORK / "models" / f"{a}-{b}", {}
        folder.mkdir(parents=True, exist_ok=True)
        for part, f in catalog[f"{a}-{b}"][0]["files"].items():
            if part not in PARTS:
                continue
            path = folder / part
            if not path.exists():
                path.write_bytes(gzip.decompress(urllib.request.urlopen(f"{MODELS}/{f['path']}").read()))
            files[PARTS[part]] = {"name": f"http://127.0.0.1:8899/{a}-{b}/{part}", "size": path.stat().st_size,
                                  "expectedSha256Hash": hashlib.sha256(path.read_bytes()).hexdigest()}
        registry[a + b] = files
    (WORK / "models/registry.json").write_text(json.dumps(registry))


def install():
    """Instala o tradutor e corrige dois defeitos dele no Node: módulos do worker e uma corrida na fila."""
    pkg = WORK / "node_modules/@browsermt/bergamot-translator"
    if not pkg.exists():
        subprocess.run(["npm", "install", "--no-audit", "--no-fund"], cwd=WORK, check=True)
    (pkg / "worker/package.json").write_text('{"type":"commonjs"}')
    js = (pkg / "translator.js").read_text()
    if "if (!batch)" not in js:
        (pkg / "translator.js").write_text(js.replace("const batch = this.queue.shift();",
                                                      "const batch = this.queue.shift(); if (!batch) { worker.idle = true; return; }", 1))


class Memory:
    """Memória de tradução: cada frase é traduzida uma vez só."""

    def __init__(self, path=CACHE):
        self.db = sqlite3.connect(path)
        self.db.execute("CREATE TABLE IF NOT EXISTS mt(pair TEXT, src TEXT, dst TEXT, PRIMARY KEY(pair, src)) WITHOUT ROWID")

    def fill(self, a, b, texts):
        have = {s for (s,) in self.db.execute("SELECT src FROM mt WHERE pair=?", (a + b,))}
        todo = sorted({t for t in texts if t and t not in have}, key=len)
        print(f"{a}->{b}: {len(todo)} frases novas", flush=True)
        for i in range(0, len(todo), 40000):
            part = todo[i:i + 40000]
            with tempfile.TemporaryDirectory() as d:
                src, dst = Path(d, "in.json"), Path(d, "out.json")
                src.write_text(json.dumps(part))
                subprocess.run(["node", "mt.mjs", a, b, str(src), str(dst)], cwd=WORK, check=True, env={**os.environ, "W": str(os.cpu_count() or 2)})
                self.db.executemany("INSERT OR REPLACE INTO mt VALUES(?,?,?)", [(a + b, s, t) for s, t in zip(part, json.loads(dst.read_text()))])
                self.db.commit()

    def table(self, a, b):
        return dict(self.db.execute("SELECT src, dst FROM mt WHERE pair=?", (a + b,)))


GLOSSARY = {norm(k): v for k, v in json.loads((ROOT / "data/reference/glossary_pt.json").read_text(encoding="utf-8")).items()} \
    if (ROOT / "data/reference/glossary_pt.json").exists() else {}


def polish(src, dst):
    """Corrige o português traduzido: glossário de cozinha, erros conhecidos e maiúsculas de título em inglês."""
    if norm(src) in GLOSSARY:
        return GLOSSARY[norm(src)]
    for seen, wrong, right in FIX:
        if re.search(seen, src, re.I):
            dst = re.sub(wrong, right, dst, flags=re.I)
    return dst


def title(text):
    """'Peito De Frango Com Arroz' -> 'Peito de frango com arroz'; nomes próprios de lugar ficam."""
    words = re.sub(r"(?i)\s*\(?\btradução\)?$|(?<=[a-zà-ú)])tradução$|\s+em (?:português|inglês)(?=$| \()", "", text.strip()).split(" ")  # sobras do modelo
    out = [words[0][:1].upper() + words[0][1:]] + [w if w.isupper() and len(w) > 1 and len(words) > 2 and not text.isupper() or "'" in w else w[:1].lower() + w[1:] for w in words[1:]]
    return " ".join(out)


def rows(name):
    path = ROOT / f"data/normalized/{name}.jsonl"
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []


@contextlib.contextmanager
def translator(pairs):
    """Memória de tradução com o tradutor pronto para os pares pedidos."""
    install()
    models(pairs)
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 8899), functools.partial(Quiet, directory=str(WORK / "models")))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield Memory()
    finally:
        server.shutdown()


def main():
    world, others = rows("world"), rows("wikibooks")
    langs = sorted({r["lang"] for r in world})
    with translator([*[(x, "en") for x in langs], ("en", "pt"), ("pt", "en")]) as memory:
        fill(memory, world, others, langs)


def fill(memory, world, others, langs):
    english = set()
    parts = lambda r: [r["title"], *r["ingredients"], *r["steps"]]
    for x in langs:
        mine = [r for r in world if r["lang"] == x]
        memory.fill(x, "en", [t for r in mine for t in [r["title"], *(prepare(x, i) for i in r["ingredients"]), *r["steps"], *r["context"], r["intro"]]])
        if x != "pt":
            to = memory.table(x, "en")
            english |= {to[t] for r in mine for t in [r["title"], *(prepare(x, i) for i in r["ingredients"]), *r["steps"]] if t in to}
    for r in others:
        english.update(parts(r))
    for r in rows("foodcom") + rows("web") + rows("global"):  # o que a gramática e o dicionário de cozinha já traduzem não passa pelo modelo
        english.update([t for t in [r["title"]] if title_any(t) is None] + [i for i in r["ingredients"] if ingredient_pt(i) is None])
    memory.fill("en", "pt", english)


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


if __name__ == "__main__":
    main()
