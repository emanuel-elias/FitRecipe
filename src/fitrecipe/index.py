"""Acervo e busca. O texto fica no SQLite (FTS5); filtros, contagem e ordem rodam em vetores na memória, em cerca de 1 ms."""
import difflib
import gzip
import hashlib
import json
import lzma
import math
import os
import re
import shutil
import sqlite3
from collections import OrderedDict
from pathlib import Path
from threading import Lock, local

import numpy as np

from .classify import category, fit_score, glycemic_load, priority, protein_types, title_proteins, tags as make_tags
from .cuisines import CUISINES, REGIONS, find, region_codes
from .labels import CATEGORIES, PROTEINS, TAGS, label, limit
from .nutrients import BY_TAG, GROUPS, MICRO, NUTRIENTS, RICH_SHARE
from .nutrition import _ALIAS, BY_NAME, analyse, norm, richest
from .query import TITLE_ONLY, WORDS, _sing, understand

NUTRI = ("kcal", "protein", "carbs", "fat", "fiber", "sugar", "satfat", "sodium", "gi", "gl")
# Os nutrientes mais procurados aparecem primeiro no filtro.
POPULAR = {NUTRIENTS[k]["tag"]: 99 - i for i, k in enumerate(("iron", "calcium", "magnesium", "zinc", "potassium", "selenium", "vitd", "b12", "vitc", "vita", "folate", "vite", "vitk", "b6"))}
RICHEST = {k: list(zip(*richest(k))) for k in NUTRIENTS}
SCHEMA = """
CREATE TABLE recipes(
 id INTEGER PRIMARY KEY, slug TEXT UNIQUE, lang TEXT, title_en TEXT, title_pt TEXT, cuisines TEXT, category TEXT, servings REAL, minutes INT,
 ingredients_en TEXT, ingredients_pt TEXT, steps_en TEXT, steps_pt TEXT, tags TEXT, proteins TEXT,
 kcal REAL, protein REAL, carbs REAL, fat REAL, fiber REAL, sugar REAL, satfat REAL, sodium REAL, gi INT, gl REAL, micro BLOB,
 nutrition_from TEXT, partial INT, score INT, quality REAL, photo INT, photo_exact INT, source TEXT, url TEXT, license TEXT, author TEXT);
CREATE TABLE word(en TEXT PRIMARY KEY, pt TEXT) WITHOUT ROWID;
CREATE TABLE photos(id INTEGER PRIMARY KEY, file TEXT, dish_en TEXT, dish_pt TEXT, author TEXT, license TEXT, license_url TEXT, page TEXT);
CREATE TABLE vocab(word TEXT PRIMARY KEY) WITHOUT ROWID;
CREATE VIRTUAL TABLE names USING fts5(title, content='', columnsize=0, tokenize='porter unicode61 remove_diacritics 2');
CREATE VIRTUAL TABLE fts USING fts5(foods, ingredients, extra, content='', columnsize=0, detail=column, tokenize='porter unicode61 remove_diacritics 2');
"""
COLUMNS = [c for part in re.search(r"recipes\((.*?)\);", SCHEMA, re.S)[1].split(",") if (c := part.split()[0])]
RANGES = {"kcal_max": ("kcal", "<="), "protein_min": ("protein", ">="), "fat_max": ("fat", "<="), "carbs_max": ("carbs", "<="),
          "minutes_max": ("minutes", "<=")}
RANGE_OF = {v: k for k, v in RANGES.items()}
SORTS = {"proteina": ("protein", -1), "calorias": ("kcal", 1), "tempo": ("minutes", 1), "gordura": ("fat", 1), "glicemia": ("gl", 1), "score": ("score", -1)}
_ASKED = re.compile(r"^(?:(?:quero|i want|receitas?|recipes?)(?: (?:de|do|da|para|for|of))? )+(?:um |uma |an? )?")
# Primeira página: um prato conhecido por país, com foto em data/photos. Os dois primeiros aparecem maiores.
WORLD = ("br Feijoada|jp Sushi|mx Tacos|it Lasagna|in Butter chicken|lb Sfihas|es Paella|gr Greek salad|th Pad thai|kr Bibimbap|ar Empanadas|vn Pho|pe Ceviche|fr Ratatouille|"
         "ru Borscht|ye Mandi|cn Dumplings|ma Couscous|us Burger|tr Kebabs|jm Jerk chicken|au Shrimp|il Shakshuka|de Schnitzel|pl Pierogi|gb Shepherd's pie|no Salmon|hu Goulash|ng Jollof rice|id Satay")
CARD = ("id, slug, title_en, title_pt, cuisines, category, servings, minutes, tags, proteins, kcal, protein, carbs, fat, fiber, gl, score, source, photo, photo_exact, "
        "steps_en != '[]' AS full")


def pack(n):
    """Vitaminas e minerais de uma porção, em milésimos do valor diário (2 bytes cada); None vira 65535."""
    return None if n.get(MICRO[0]) is None else np.array([min(65000, round(1000 * n[k] / NUTRIENTS[k]["daily"])) for k in MICRO], dtype="<u2").tobytes()


def micro(blob):
    """{nutriente: parte do valor diário} a partir do que pack() gravou."""
    return dict(zip(MICRO, (np.frombuffer(blob, dtype="<u2") / 1000).round(3).tolist())) if blob else {}


def unpack(path):
    """O repositório leva o banco comprimido (recipes.db.xz ou .gz); na primeira vez ele é aberto ao lado."""
    path = Path(path)
    for ext, opener in ((".xz", lzma.open), (".gz", gzip.open)):
        packed = path.with_name(path.name + ext)
        if not path.exists() and packed.exists():
            tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
            with opener(packed) as src, open(tmp, "wb") as out:
                shutil.copyfileobj(src, out, 1 << 20)
            tmp.replace(path)
    return path


def connect(path, write=False):
    path = Path(path) if write else unpack(path)
    db = sqlite3.connect(path if write else f"file:{path}?mode=ro", uri=not write, check_same_thread=False)
    db.row_factory = sqlite3.Row
    if not write:
        db.executescript("PRAGMA mmap_size=536870912; PRAGMA cache_size=-32000; PRAGMA query_only=1;")
    return db


def create(path):
    db = connect(path, write=True)
    db.executescript(SCHEMA)
    return db


def prepare(r, min_score=None):
    """Classifica uma receita já bilíngue. Devolve a linha do banco, ou None se ela fica fora.

    Regra do produto: sem porções, calorias e macros a receita não entra."""
    ing = r["ingredients_en"]
    nutri = analyse(ing, r.get("servings"), r.get("grams"))
    origin = "estimate"
    if r.get("nutrition"):  # valores publicados pela fonte têm prioridade sobre a estimativa
        micro = nutri["per_serving"] or {}
        nutri["per_serving"] = {**{k: micro.get(k) if r.get("margin") else None for k in MICRO}, **r["nutrition"]}
        origin = "source"
    nutri["all_recognised"] &= r.get("whole", True)  # lista incompleta não permite afirmar "sem glúten" ou "vegana"
    nutri["flags"] += r.get("also", "")
    n = nutri["per_serving"]
    if not n or not r.get("servings") or any(n.get(k) is None for k in ("kcal", "protein", "carbs", "fat")):
        return None
    score = fit_score(n)
    if min_score is not None and score < min_score:
        return None
    if r.get("nutrition") and n["carbs"] - (n.get("fiber") or 0) >= 5 and not (r.get("margin") and nutri["coverage"] >= .8):
        nutri["gi"] = None  # a lista não bate com a nutrição publicada: o índice dela também não valeria
    n["gi"], n["gl"] = nutri["gi"], glycemic_load(n, nutri["gi"])
    steps = r.get("steps_en") or []
    about = " ".join(filter(None, [r["title_en"], r.get("category"), r.get("keywords")]))
    tg = make_tags(ing, nutri, r.get("minutes"), margin=r.get("margin") or 1, about=about, method=" ".join(steps) + r.get("method", ""))
    if steps:
        tg.append("passo-a-passo")
    where = r.get("cuisines") if r.get("cuisines") is not None else find(r["title_en"], (), " ".join(r.get("context") or []))
    # Ordem padrão: mais proteína, menos gordura, menor carga glicêmica; depois contam o passo a passo, as avaliações e um nome bem traduzido.
    quality = priority(n, nutri["gi"]) + 14 * bool(steps) - r.get("rough", 0) - max(0, n["kcal"] - 700) / 20 + 4 * bool(r.get("photo_exact")) + min(8, 1.4 * math.log2(1 + (r.get("reviews") or 0)))
    foods = " ; ".join(" ".join(BY_NAME[f]["aliases"]) for f in nutri["foods"])  # é o que deixa "frango" achar "chicken"
    cat = category(r["title_en"], " ".join(filter(None, [r.get("category"), r.get("keywords")])), n["protein"])
    kinds = list(dict.fromkeys([*title_proteins(r["title_en"]), *protein_types(nutri["protein_by_food"])]))
    codes = [*(t for t in tg if t not in BY_TAG), *kinds, *(f"c-{c}" for c in where), f"k-{cat}"]
    dump = lambda v: json.dumps(v, ensure_ascii=False, separators=(",", ":"))
    return {"slug": r["slug"], "lang": r.get("lang", "en"), "title_en": r["title_en"], "title_pt": r["title_pt"], "cuisines": " ".join(where), "category": cat,
            "servings": r["servings"], "minutes": r.get("minutes"), "ingredients_en": dump(ing), "ingredients_pt": dump(r["ingredients_pt"]) if r.get("ingredients_pt") else None,
            "steps_en": dump(steps), "steps_pt": dump(r.get("steps_pt") or []), "tags": " ".join(tg), "proteins": " ".join(kinds), **{k: n.get(k) for k in NUTRI}, "micro": pack(n),
            "nutrition_from": origin, "partial": int(bool(r.get("partial"))), "score": score, "quality": round(quality, 2), "photo": r.get("photo_id"),
            "photo_exact": int(bool(r.get("photo_exact"))), "source": r["source"], "url": r.get("url"), "license": r["license"], "author": r.get("author"),
            "_fts": (f"{r['title_en']} ; {r['title_pt']}", foods, " ; ".join([*ing, *(r.get("ingredients_pt") or [])]),
                     " ".join(filter(None, [r.get("keywords"), *(label(t, x) for t in codes for x in ("pt", "en"))])))}


def write(db, rows, words=None, photos=()):
    """Grava em ordem de qualidade: o id de cada receita é a posição dela."""
    rows = sorted(rows, key=lambda x: (-x["quality"], x["slug"]))
    seen = set()
    marks = ",".join("?" * len(COLUMNS))
    for i, x in enumerate(rows, 1):
        db.execute(f"INSERT INTO recipes({','.join(COLUMNS)}) VALUES({marks})", [i, *(x[c] for c in COLUMNS[1:])])
        db.execute("INSERT INTO names(rowid,title) VALUES(?,?)", (i, x["_fts"][0]))
        seen.update(re.findall(r"[a-z]{5,}", norm(x["_fts"][0])))
    _fill(db, [x["_fts"][1:] for x in rows])
    db.executemany("INSERT OR IGNORE INTO vocab VALUES(?)", [(w,) for w in seen | set(WORDS)])
    db.executemany("INSERT OR REPLACE INTO word VALUES(?,?)", (words or {}).items())
    db.executemany("INSERT INTO photos VALUES(:id,:file,:dish_en,:dish_pt,:author,:license,:license_url,:page)", photos)
    db.execute("INSERT INTO fts(fts) VALUES('optimize')")
    db.execute("INSERT INTO names(names) VALUES('optimize')")
    db.commit()
    return len(rows)


def _quote(term):
    return '"' + re.sub(r'["\0]', "", term) + '"'


def _parts(term):
    return re.findall(r"\w+", norm(term))


def _phrases():
    """Os termos compostos que a busca conhece: "arroz integral", "carne moída", "stir-fry"."""
    terms = {*_ALIAS, *(a for f in BY_NAME.values() for a in f["aliases"]), *WORDS, *WORDS.values(), *(w for v in WORDS.values() for w in v.split())}
    return {" ".join(p) for t in terms if len(p := _parts(t)) > 1}


def _fill(db, texts):
    """O índice principal guarda só a coluna de cada palavra, sem a posição: fica com um terço do tamanho.
    Para "arroz integral" não virar "arroz" e "integral" soltos, cada termo composto entra também como uma palavra só."""
    full = sqlite3.connect(":memory:")
    full.execute("CREATE VIRTUAL TABLE t USING fts5(foods, ingredients, extra, content='', columnsize=0, tokenize='porter unicode61 remove_diacritics 2')")
    full.executemany("INSERT INTO t(rowid,foods,ingredients,extra) VALUES(?,?,?,?)", ((i, *x) for i, x in enumerate(texts, 1)))
    joined = [{}, {}, {}]
    for p in sorted(_phrases()):
        for col, more in zip(("foods", "ingredients", "extra"), joined):
            for (i,) in full.execute("SELECT rowid FROM t WHERE t MATCH ?", (f'{col} : "{p}"',)):
                more.setdefault(i, []).append(p.replace(" ", ""))
    full.close()
    db.executemany("INSERT INTO fts(rowid,foods,ingredients,extra) VALUES(?,?,?,?)",
                   ((i, *(f"{text} {' '.join(more.get(i, ()))}" for text, more in zip(x, joined))) for i, x in enumerate(texts, 1)))


class LRU(OrderedDict):
    """Cache pequeno, seguro entre threads."""

    def __init__(self, size):
        super().__init__()
        self.size, self.lock = size, Lock()

    def find(self, key, make):
        with self.lock:
            if key in self:
                self.move_to_end(key)
                return self[key]
        value = make()
        with self.lock:
            self[key] = value
            while len(self) > self.size:
                self.popitem(last=False)
        return value


class Store:
    """O acervo aberto: uma conexão por thread e as colunas de filtro em numpy."""

    def __init__(self, path):
        self.path, self._local = unpack(path), local()
        self._posts, self._pages = LRU(1500), LRU(4000)
        rows = self.db.execute("SELECT kcal,protein,carbs,fat,fiber,minutes,gl,score,quality,length(title_en),photo IS NOT NULL FROM recipes ORDER BY id").fetchall()
        data = np.array([tuple(np.nan if v is None else v for v in r) for r in rows], dtype=np.float32).reshape(-1, 11)
        self.n = len(rows)
        self.col = dict(zip(("kcal", "protein", "carbs", "fat", "fiber", "minutes", "gl", "score", "quality", "length", "photo"), data.T))
        # Desempate: primeiro a qualidade, depois títulos curtos, que costumam ser o prato em si.
        self.base = self.col["quality"] - np.minimum(self.col["length"], 90) / 9 + 3 * self.col["photo"]
        none = b"\0" * (2 * len(MICRO))
        self.micro = np.frombuffer(b"".join(m or none for (m,) in self.db.execute("SELECT micro FROM recipes ORDER BY id")), dtype="<u2").reshape(-1, len(MICRO))
        self.has = {}
        for i, (t, p, c, k) in enumerate(self.db.execute("SELECT tags, proteins, cuisines, category FROM recipes ORDER BY id")):
            for tag in (*t.split(), *p.split(), *(f"c-{x}" for x in c.split()), f"k-{k}"):
                if tag not in self.has:
                    self.has[tag] = np.zeros(self.n, dtype=bool)
                self.has[tag][i] = True
        none = np.zeros(self.n, dtype=bool)
        for g in REGIONS:
            self.has[f"g-{g}"] = np.logical_or.reduce([none, *(self.has[f"c-{c}"] for c in region_codes(g) if f"c-{c}" in self.has)])
        if "sem-porco-alcool" in self.has:  # a cozinha do mundo muçulmano só mostra pratos sem porco nem álcool
            self.has["g-muslim"] = self.has["g-muslim"] & self.has["sem-porco-alcool"]
        self._vocab = {}
        for (w,) in self.db.execute("SELECT word FROM vocab"):
            self._vocab.setdefault(w[0], []).append(w)
        self._stats = {}

    @property
    def db(self):
        if not hasattr(self._local, "db"):
            self._local.db = connect(self.path)
        return self._local.db

    def post(self, columns, words):
        """Máscara das receitas que têm alguma das palavras nessas colunas."""
        def make():
            mask = np.zeros(self.n, dtype=bool)
            rest = [c for c in columns.split() if c != "title"]
            tables = [("names", " OR ".join(map(_quote, words)))] if "title" in columns else []
            if rest:  # aqui um termo composto é uma palavra só; ver _fill
                tables.append(("fts", f"{{{' '.join(rest)}}} : (" + " OR ".join(_quote("".join(_parts(w))) for w in words) + ")"))
            for table, match in tables:
                ids = np.fromiter((i for (i,) in self.db.execute(f"SELECT rowid FROM {table} WHERE {table} MATCH ?", (match,))), dtype=np.int64)
                mask[ids - 1] = True
            return mask
        return self._posts.find((columns, tuple(words)), make)

    def _near(self, word):
        """A palavra do acervo mais parecida, para erros de digitação ("estrogonof" -> "stroganoff")."""
        pool = [w for c in {word[0], *word[1:2]} for w in self._vocab.get(c, ()) if abs(len(w) - len(word)) <= 2]
        return next(iter(difflib.get_close_matches(word, pool, n=1, cutoff=.78)), None)

    def _group(self, g):
        """(máscara em qualquer lugar, máscara no título) de um termo com seus sinônimos."""
        # Nomes de prato não olham a coluna de alimentos, onde "cake flour" faria toda farinha virar bolo.
        # Alimentos não olham a coluna extra, onde a etiqueta "Tofu e soja" faria todo edamame virar tofu.
        where = "title" if _sing(norm(g[0])) in TITLE_ONLY else "title ingredients extra" if g[0] in WORDS else "title foods ingredients" if norm(g[0]) in _ALIAS else "title foods ingredients extra"
        mask = self.post(where, g)
        if not mask.any() and len(g[0]) >= 5 and (near := self._near(norm(g[0]))):
            g = [near, *WORDS.get(near, "").split()]
            mask = self.post("title ingredients extra", g)
        return mask, self.post("title", g)

    def filter(self, u, tags=(), proteins=(), cuisines=(), ranges=None):
        """Máscara dos filtros (sem os termos) e a lista de etiquetas aplicadas."""
        keep = np.ones(self.n, dtype=bool)
        limits = [*u["limits"], *((*RANGES[k], v) for k, v in (ranges or {}).items() if v is not None)]
        for col, op, val in limits:
            keep &= self.col[col] <= val if op == "<=" else self.col[col] >= val
        empty = np.zeros(self.n, dtype=bool)
        any_of = lambda codes: np.logical_or.reduce([empty, *(self.has.get(c, empty) for c in codes)])
        kinds = [p for p in dict.fromkeys([*u.get("proteins", []), *proteins]) if p in PROTEINS]
        places = [c for c in dict.fromkeys([*u.get("cuisines", []), *cuisines]) if c[2:] in CUISINES or c[2:] in REGIONS]
        every = [t for t in dict.fromkeys([*u["tags"], *tags]) if t in TAGS]
        courses = [t for t in tags if t[:2] == "k-" and t[2:] in CATEGORIES]
        for group in (kinds, places, courses):  # dentro do grupo, um OU outro
            if group:
                keep &= any_of(group)
        for t in every:
            keep &= self.has.get(t, empty)
        for g in u["exclude"]:
            keep &= ~self.post("title foods ingredients", g)
        return keep, {"tags": every, "proteins": kinds, "cuisines": places}

    def search(self, q="", tags=(), proteins=(), cuisines=(), ranges=None, sort=None, page=1, size=24, lang="pt", understood=None, meaning=None):
        key = (norm(q or "").strip(), *map(tuple, (tags, proteins, cuisines)), tuple(sorted((ranges or {}).items())), sort, page, size, lang)
        make = lambda: self._search(q, tags, proteins, cuisines, ranges, sort, page, size, lang, understood, meaning)
        return make() if understood or meaning else self._pages.find(key, make)

    def _search(self, q, tags, proteins, cuisines, ranges, sort, page, size, lang, understood, meaning):
        u = understood or understand(q)
        keep, applied = self.filter(u, tags, proteins, cuisines, ranges)
        groups, relaxed = [self._group(g) for g in u["terms"]], False
        found, rank = keep, self.base
        rich = [BY_TAG[x] for x in applied["tags"] if x in BY_TAG]
        for k in rich:  # quem pede "rica em ferro" vê primeiro as que têm mais ferro
            rank = rank + 20 * np.minimum((self.col["fiber"] / NUTRIENTS[k]["daily"]) if k == "fiber" else self.micro[:, MICRO.index(k)] / 1000, 2)
        if groups:
            found = np.logical_and.reduce([keep, *(m for m, _ in groups)])
            if not found.any() and len(groups) > 1:
                found = keep & np.logical_or.reduce([m for m, _ in groups])
                relaxed = bool(found.any())
                rank = rank + 200 * sum(m.astype(np.float32) for m, _ in groups)
            rank = rank + 60 * sum(t.astype(np.float32) for _, t in groups)
            words = _ASKED.sub("", norm(q or "").strip(" ?!."))
            if " " in words:  # quem escreve "pão de queijo" quer a receita com esse nome, não pão com queijo
                rank = rank + 120 * self.post("title", [words])
            for g in u["terms"]:  # "churrasco" acha barbecue, mas quem tem "churrasco" no título vem antes
                if _sing(norm(g[0])) in TITLE_ONLY:
                    rank = rank + 30 * self.post("title", [_sing(norm(g[0]))])
        if meaning is not None and int(found.sum()) < size:  # poucas palavras em comum: completa com a busca por sentido
            near = meaning(keep, size)
            extra = np.zeros(self.n, dtype=np.float32)
            extra[near] = 50 - np.arange(len(near))
            picked = np.zeros(self.n, dtype=bool)
            picked[near] = True
            rank, found = np.where(found, rank + 500, extra), found | picked
        ids = np.flatnonzero(found)
        if sort in SORTS:
            col, sign = SORTS[sort]
            value = np.nan_to_num(self.col[col][ids] * sign, nan=np.inf)
            order = np.lexsort((-rank[ids], value))
        else:
            value = -rank[ids]
            last = page * size
            if last < len(ids):  # só ordena o que vai aparecer
                top = np.argpartition(value, last)[:last]
                ids, value = ids[top], value[top]
            order = np.lexsort((ids, value))
        chosen = (ids[order][(page - 1) * size:page * size] + 1).tolist()
        return {"total": int(found.sum()), "page": page, "results": self.cards(chosen, lang, rich), "relaxed": relaxed, **applied,
                "understood": [*(limit(*x, lang) for x in u["limits"]), *(label(t, lang) for t in [*u["tags"], *u.get("proteins", []), *u.get("cuisines", [])]),
                               *(("without " if lang == "en" else "sem ") + g[0] for g in u["exclude"])]}

    def cards(self, ids, lang, rich=()):
        rows = {r["id"]: r for r in self.db.execute(f"SELECT {CARD} FROM recipes WHERE id IN ({','.join('?' * len(ids))})", ids)}
        out = [self._card(rows[i], lang) for i in ids]
        for d in out if rich else ():
            d["rich"] = [{"label": NUTRIENTS[k]["en" if lang == "en" else "pt"], "share": round(float(rows[d["id"]]["fiber"] / 25 if k == "fiber" else self.micro[d["id"] - 1, MICRO.index(k)] / 1000), 2)} for k in rich]
        return out

    def _photo(self, r, lang):
        p = r["photo"] and self.db.execute("SELECT * FROM photos WHERE id=?", (r["photo"],)).fetchone()
        return {"src": f"/photos/{p['file']}", "exact": bool(r["photo_exact"]), "dish": p["dish_en" if lang == "en" else "dish_pt"], "author": p["author"],
                "license": p["license"], "license_url": p["license_url"], "page": p["page"]} if p else None

    def _card(self, r, lang):
        d = {k: r[k] for k in ("slug", "servings", "minutes", "kcal", "protein", "carbs", "fat", "gl", "score", "source")}
        return {**d, "id": r["id"], "title": r["title_en" if lang == "en" else "title_pt"], "full": bool(r["full"]), "photo": self._photo(r, lang),
                "cuisine": ", ".join(label(f"c-{c}", lang) for c in r["cuisines"].split()), "category": label(f"k-{r['category']}", lang),
                "tags": r["tags"].split(), "proteins": r["proteins"].split()}

    def get(self, key, lang="pt"):
        """Receita completa, por slug ou id, no idioma pedido."""
        r = self.db.execute(f"SELECT *, steps_en != '[]' AS full FROM recipes WHERE {'id' if isinstance(key, int) else 'slug'}=?", (key,)).fetchone()
        if not r:
            return None
        en = lang == "en"
        ing = json.loads(r["ingredients_en"])
        if not en:
            ing = json.loads(r["ingredients_pt"]) if r["ingredients_pt"] else [self._word(i) for i in ing]
        return {**self._card(r, lang), **{k: r[k] for k in (*NUTRI, "nutrition_from", "url", "license", "author")}, "partial": bool(r["partial"]), "micro": self._micro(r["micro"], lang),
                "lang": r["lang"], "translated": r["lang"] != lang, "ingredients": ing, "steps": json.loads(r["steps_en" if en else "steps_pt"]),
                "cuisines": r["cuisines"].split(), "similar": self.similar(r, lang)}

    @staticmethod
    def _micro(blob, lang):
        """Vitaminas e minerais de uma porção, para a página da receita."""
        return [{"id": k, "label": NUTRIENTS[k]["en" if lang == "en" else "pt"], "group": NUTRIENTS[k]["group"], "amount": round(v * NUTRIENTS[k]["daily"], 2), "unit": NUTRIENTS[k]["unit"],
                 "share": v, "rich": v >= RICH_SHARE} for k, v in micro(blob).items()]

    def _word(self, en):
        hit = self.db.execute("SELECT pt FROM word WHERE en=?", (en.lower(),)).fetchone()
        return hit[0] if hit else en

    def similar(self, r, lang, k=4):
        """Mesmos ingredientes principais, mesma proteína e mesmo tipo de prato."""
        foods = analyse(tuple(json.loads(r["ingredients_en"])), None)["foods"]
        main = [f for f in foods if BY_NAME[f]["protein"] >= 5 or BY_NAME[f]["each"] >= 60][:4]
        score = self.base / 50
        for f in main:
            score = score + self.post("foods", [f])
        for t in (*r["proteins"].split(), f"k-{r['category']}", *(f"c-{c}" for c in r["cuisines"].split())):
            score = score + self.has[t] if t in self.has else score
        score[r["id"] - 1] = -1
        top = np.argpartition(-score, min(k, self.n - 1))[:k] if self.n > k else np.arange(self.n)
        return self.cards([int(i) + 1 for i in sorted(top, key=lambda i: -score[i]) if i != r["id"] - 1], lang)

    def saved(self, slugs, lang="pt"):
        """Cartões das receitas pedidas pelo endereço, na mesma ordem; as que não existem ficam de fora."""
        ids = {s: i for s, i in self.db.execute(f"SELECT slug, id FROM recipes WHERE slug IN ({','.join('?' * len(slugs))})", list(slugs))}
        return self.cards([ids[s] for s in dict.fromkeys(slugs) if s in ids], lang) if ids else []

    def _world(self, lang):
        out = []
        for code, dish in (x.split(" ", 1) for x in WORLD.split("|")):
            p = self.db.execute("SELECT file, dish_pt FROM photos WHERE dish_en=? ORDER BY id LIMIT 1", (dish,)).fetchone()
            if p and (n := int(self.has[f"c-{code}"].sum()) if f"c-{code}" in self.has else 0):
                out.append({"id": f"c-{code}", "dish": dish if lang == "en" else p["dish_pt"], "photo": f"/photos/{p['file']}", "count": n})
        return out

    def stats(self, lang="pt"):
        if lang not in self._stats:
            count = lambda t: int(self.has[t].sum()) if t in self.has else 0
            group = lambda codes: [{"id": t, "label": label(t, lang), "count": count(t)} for t in codes]
            self._stats[lang] = {
                "total": self.n, "full": count("passo-a-passo"), "tags": group(TAGS),
                "nutrients": [{"id": g, "label": names[lang == "en"], "items": sorted(({"id": x["tag"], "label": x["en" if lang == "en" else "pt"], "count": count(x["tag"]), "foods": RICHEST[k][lang == "en"]}
                                                                                      for k, x in NUTRIENTS.items() if x["group"] == g), key=lambda c: -POPULAR.get(c["id"], 0))} for g, names in GROUPS.items()], "proteins": group(PROTEINS), "categories": group(f"k-{c}" for c in CATEGORIES),
                "regions": [{**x, "cuisines": sorted((c for c in group(f"c-{c}" for c in region_codes(x["id"][2:])) if c["count"]), key=lambda c: norm(c["label"]))}
                            for x in group(f"g-{g}" for g in REGIONS)],
                "world": self._world(lang),
                "sources": [dict(r) for r in self.db.execute("SELECT source, license, count(*) AS count FROM recipes GROUP BY source, license ORDER BY 3 DESC")]}
        return self._stats[lang]


class Meaning:
    """Busca por sentido: um vetor de 256 dimensões por receita, em .cache. Comparação exata na memória."""
    DIM = 256

    def __init__(self, folder, model, embed):
        folder.mkdir(parents=True, exist_ok=True)
        key = hashlib.sha256(f"{model}/{self.DIM}".encode()).hexdigest()[:12]
        self.db = sqlite3.connect(folder / f"vectors-{key}.sqlite", check_same_thread=False, timeout=60)
        self.db.execute("CREATE TABLE IF NOT EXISTS v(slug TEXT PRIMARY KEY, vector BLOB)")
        self.embed, self.ids, self.vectors, self._lock = embed, None, None, Lock()

    def _unit(self, v):
        v = np.asarray(v, dtype=np.float32)[..., :self.DIM]
        return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

    def sync(self, store, progress=lambda done, total: None, batch=64):
        """Calcula só o que falta. Pode ser interrompido e continuar depois."""
        known = {s for (s,) in self.db.execute("SELECT slug FROM v")}
        todo = [r for r in store.db.execute("SELECT slug, title_en, title_pt, category, ingredients_en FROM recipes") if r["slug"] not in known]
        for i in range(0, len(todo), batch):
            part = todo[i:i + batch]
            vec = self._unit(self.embed([f"{r['title_en']} / {r['title_pt']}. {r['category']}. " + "; ".join(json.loads(r["ingredients_en"]))[:400] for r in part]))
            self.db.executemany("INSERT OR REPLACE INTO v VALUES(?,?)", [(r["slug"], v.astype(np.float16).tobytes()) for r, v in zip(part, vec)])
            self.db.commit()
            progress(min(i + batch, len(todo)), len(todo))
        self.load(store)
        return len(todo)

    def load(self, store):
        ids = dict(store.db.execute("SELECT slug, id FROM recipes").fetchall())
        rows = [(ids[s] - 1, v) for s, v in self.db.execute("SELECT slug, vector FROM v") if s in ids]
        if rows:
            self.ids = np.array([i for i, _ in rows])
            self.vectors = np.stack([np.frombuffer(v, dtype=np.float16) for _, v in rows]).astype(np.float32)
        return len(rows)

    def nearest(self, text, keep, limit):
        """Posições (id - 1) das receitas permitidas mais próximas do texto."""
        q = self._unit(self.embed([text])[0])
        scores = np.where(keep[self.ids], self.vectors @ q, -np.inf)
        top = np.argsort(-scores)[:limit]
        return self.ids[top[np.isfinite(scores[top])]]
