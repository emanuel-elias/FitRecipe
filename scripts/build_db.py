"""Junta as fontes, já em português e inglês, em data/recipes.db e data/recipes.db.xz. Uso: python scripts/build_db.py

Rode antes os import_*.py e o translate.py. Veja docs/pt/acervo.md."""
import argparse, collections, hashlib, json, lzma, re, shutil, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from fitrecipe import classify, cuisines, index  # noqa: E402
from fitrecipe.nutrition import analyse, norm  # noqa: E402
from kitchen_words import RUDE, prepare  # noqa: E402
from ingredients_pt import ingredient_pt  # noqa: E402
from titles_pt import title_any  # noqa: E402
from translate import Memory, fractions, polish, rows, title  # noqa: E402

# Pratos cuja foto mostra carne ou peixe: não ilustram uma receita vegetariana.
MEATY = re.compile(r"(?i)stroganoff|sukiyaki|korean|feijoada|mandi|biryani|goulash|haggis|pie$|stew|gumbo|jambalaya|touff|paella|coq|bourg|cassoulet|satay|larb|pho|kung|sweet and sour|tso|mapo|chow mein|ramen|sushi|teriyaki|yakitori|bulgogi|bibimbap|"
                   r"tandoori|chicken|souvlaki|moussaka|kebab|jollof|enchilada|fajita|burrito|taco|pozole|ceviche|^chili|lasagna|bolognese|cordon|schnitzel|meat|sloppy|^burger|pot roast|ribs|brisket|pork|steak|lamb|duck|"
                   r"stir-fry|turkey|tuna|salmon|shrimp|scallop|crab|mussel|chowder|calamari|fish|sardine|broccoli$|cabbage|sandwich|wrap|sausage|noodles|^rice$|kibbeh|sfiha|lahmacun|churrasco|cold cuts|p[âa]t[ée]$|^curry$|empanada|dumpling|wonton|egg rolls|^sauce$|quinoa salad|summer rolls|tom kha|fried rice|congee|udon|^casserole$")
# Sem um prato conhecido no título, a foto segue o tipo de refeição e depois a proteína principal.
BY_COURSE = {"drink": "Smoothie", "soup": "Vegetable soup", "salad": "Green salad", "bread": "Bread", "dessert": "Fruit crisp", "sauce": "Dip", "snack": "Granola bars"}
BY_PROTEIN = {"p-frango": "Grilled chicken", "p-peru": "Roast turkey", "p-bovina": "Steak", "p-suina": "Pork chops", "p-cordeiro": "Roast lamb", "p-peixe": "Baked fish", "p-frutos-do-mar": "Shrimp",
              "p-ovos": "Eggs", "p-leguminosas": "Beans", "p-soja": "Tofu", "p-laticinios": "Cheese", "p-castanhas": "Nuts", "p-whey": "Protein shake"}
SERVED = {"Stew", "Vegetable soup", "Tomato soup", "Green salad", "Sandwich", "Wrap", "Noodles", "Casserole", "Bread", "Rice"}
ROUGH = {"Povarenok.ru", "RecetasGratis", "México en mi cocina", "Directo al Paladar", "cookpad.com", "Vitónica", "elmueble.com"}
DEMONYM_ONLY = {"it": "it"}  # no livro italiano, um prato sem outra pista é italiano


NOISE = re.compile(r"^(Hot[ée]is (em|pr[óo]ximos? a:?)|Categoria:|Categoria fotos d[oae]|Mais fotos d[oae]|Mais importante:) ?", re.I)


def tidy(en, pt):
    """Conserta vícios do tradutor nos títulos: 'Hotéis em …', artigo na frente, palavra repetida, nome próprio em minúscula."""
    pt = NOISE.sub("", pt)
    if not re.match(r"(?i)(the|an?|o|os|as|à) ", en):
        pt = re.sub(r"^(O|A|Os|As) (?=\w)", "", pt)
    if not re.search(r"\b(\w{4,}) \1\b", en.lower()):
        pt = re.sub(r"\b(\w{4,}) \1\b", r"\1", pt)
    pt = re.sub(r"(?<=[a-zà-ú]-)([A-ZÀ-Ú])(?=[a-zà-ú])", lambda m: m[1].lower(), pt)
    for name in re.findall(r"\b([A-Z][a-z]+)(?=['’]s\b)", en) + re.findall(r"(Rachael Ray|Paula Deen|South Beach|King Ranch|Rhode Island|WW)", en, re.I):
        pt = re.sub(rf"\b{re.escape(name)}\b", name.upper() if len(name) == 2 else name, pt, flags=re.I)
    return pt[:1].upper() + pt[1:]


def slug(r):
    """Endereço legível e estável: nome em inglês e o código da fonte."""
    code = r["slug"] if r["slug"].startswith("fc-") else hashlib.md5(r["slug"].encode()).hexdigest()[:6]
    return (re.sub(r"[^a-z0-9]+", "-", norm(r["title_en"]))[:70].strip("-") or "recipe") + "-" + code.replace("fc-", "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=ROOT / "data/recipes.db")
    a = ap.parse_args()
    t0, memory = time.time(), Memory()
    to_pt, count = memory.table("en", "pt"), collections.Counter()
    pt = lambda s: polish(s, to_pt[s]) if s in to_pt else s
    photos = json.loads((ROOT / "data/reference/photos.json").read_text(encoding="utf-8")) if (ROOT / "data/reference/photos.json").exists() else {"photos": [], "dishes": []}
    dishes = [(re.compile(rx, re.I), en, ids) for rx, en, ids in photos["dishes"] if rx != "."]
    by_name = {en: ids for _, en, ids in photos["dishes"]}
    seen, out, words = set(), [], {}

    chosen = {}  # receitas próprias dizem qual foto combina

    def photo(x):
        """Foto do mesmo tipo de prato. O código da receita escolhe entre as opções, sempre igual."""
        veg = "vegetariana" in x["tags"].split()
        if x["source"] == "FitRecipe" and x["title_en"] in chosen:
            ids = by_name[chosen[x["title_en"]]]
            return ids[len(x["slug"]) % len(ids)]
        fits = lambda en: en in by_name and not (veg and MEATY.search(en)) and (en != "Steak" or "p-bovina" in x["proteins"])  # "salmon steak" não é bife
        en = next((en for rx, en, _ in dishes if rx.search(x["title_en"]) and fits(en)), None)
        if en == "Grilled chicken":  # "ensopado de frango" pede a foto do ensopado
            en = next((g for rx, g, _ in dishes if g in SERVED and rx.search(x["title_en"])), None) or ("Vegetable soup" if x["category"] == "soup" else en)
        kinds = x["proteins"].split()
        main = [BY_PROTEIN[k] for k in kinds]
        # Petisco de atum mostra peixe, não barra de cereal: a foto do tipo de refeição só vem antes quando não há carne nem peixe.
        flesh = x["category"] in ("snack", "sauce", "dessert", "bread") and {"p-frango", "p-peru", "p-bovina", "p-suina", "p-cordeiro", "p-peixe", "p-frutos-do-mar"} & set(kinds)
        guesses = [*(main if flesh else ()), BY_COURSE.get(x["category"]), *main, "Granola" if x["category"] == "breakfast" else "Roasted vegetables" if veg else "Home-cooked meal"]
        ids = by_name.get(en or next((g for g in guesses if g and fits(g)), ""), [])
        return ids[int(hashlib.md5(x["slug"].encode()).hexdigest(), 16) % len(ids)] if ids else None

    def put(r, cut=classify.FIT_MIN, strict=False):
        if RUDE.search(" ".join([r["title_en"], r["title_pt"], *r["ingredients_en"], *(r.get("steps_en") or []), *(r.get("steps_pt") or [])])):
            count["tradução imprópria"] += 1
            return
        if strict and not analyse(tuple(r["ingredients_en"]), r["servings"])["all_recognised"]:
            count["ingrediente não reconhecido"] += 1
            return
        if r.get("lang", "en") != "pt":
            r["title_pt"] = tidy(r["title_en"], r["title_pt"])
        key = (norm(r["title_en"]).strip(), len(r["ingredients_en"]))
        if key in seen:
            count["repetidas"] += 1
            return
        for k in ("ingredients_en", "ingredients_pt", "steps_en", "steps_pt"):
            if r.get(k) and r.get("steps_en"):
                r[k] = [fractions(s) for s in r[k]]
        r["slug"] = slug(r)
        x = index.prepare(r, cut)
        if x:
            x["photo"] = photo(x)
            count["foto: " + ("tem" if x["photo"] else "não tem")] += 1
            seen.add(key)
            out.append(x)
            count[r["source"]] += 1
        else:
            count["sem nutrição completa ou fora do corte fitness"] += 1

    for r in json.loads((ROOT / "data/reference/seed.json").read_text(encoding="utf-8")):
        chosen |= {r["title_en"]: r["dish"]} if r.get("dish") else {}
        put({"rough": -8, **r, "slug": "fit-" + re.sub(r"\W+", "-", norm(r["title"])), "lang": "pt", "source": "FitRecipe", "license": "© Emanuel Elias", "cuisines": r.get("cuisines") or ["br"], "title_pt": r["title"],
             "ingredients_pt": r["ingredients"], "steps_pt": r["steps"]}, None)
    tables = {}
    for r in rows("world"):
        x = r["lang"]
        tables[x] = tables.get(x) or memory.table(x, "en")
        en = lambda s, x=x: tables[x].get(s, s)
        orig = x == "pt"
        context = [en(c) for c in [*r["context"], r["intro"]] if c]
        first = lambda s: s[:1].upper() + s[1:]
        r["title_en"] = first(en(r["title"]))
        where = cuisines.find(r["title_en"] + " ; " + " ; ".join(context[:-1]), (), context[-1] if r["intro"] else "")
        r["cuisines"] = where or [DEMONYM_ONLY[x]] if x in DEMONYM_ONLY else where
        r["ingredients_en"], r["steps_en"] = [en(prepare(x, i)) for i in r["ingredients"]], [en(s) for s in r["steps"]]
        r["title_pt"] = r["title"] if orig else title_any(en(r["title"])) or title(pt(en(r["title"])))
        r["ingredients_pt"] = r["ingredients"] if orig else [pt(i) for i in r["ingredients_en"]]
        r["steps_pt"] = r["steps"] if orig else [pt(s) for s in r["steps_en"]]
        # Tradução de linha curta erra: aqui todo ingrediente precisa ser um alimento conhecido.
        for k in ("title_en", "title_pt"):  # o nome original fica ao lado: é por ele que o prato é conhecido
            if norm(r[k]) != norm(r["title"]) and len(r["title"]) < 50:
                r[k] += f" ({r['title']})"
        r["rough"] = 0 if orig else 12
        put(r, strict=True)
    for r in rows("wikibooks"):
        put({**r, "title_en": r["title"], "title_pt": title_any(r["title"]) or title(pt(r["title"])), "ingredients_en": r["ingredients"], "ingredients_pt": [pt(i) for i in r["ingredients"]],
             "steps_en": r["steps"], "steps_pt": [pt(s) for s in r["steps"]]})
    for r in rows("web") + rows("global") + rows("foodcom"):  # os nomes de ingrediente se repetem: a tradução fica numa tabela só
        words.update({i.lower(): ingredient_pt(i) or pt(i) for i in r["ingredients"]})
        # Nome que passou por duas traduções sai mais estranho: fica atrás das outras na ordem padrão.
        put({**r, "title_en": r["title"], "title_pt": title_any(r["title"]) or title(pt(r["title"])), "ingredients_en": r["ingredients"], "ingredients_pt": None,
             "rough": 12 if r["source"] in ROUGH else 0})

    tmp = a.out.with_suffix(".tmp")
    tmp.unlink(missing_ok=True)
    db = index.create(tmp)
    n = index.write(db, out, words, photos["photos"])
    db.executescript("ANALYZE; VACUUM;")
    db.close()
    tmp.replace(a.out)
    with open(a.out, "rb") as src, lzma.open(f"{a.out}.xz", "wb", preset=9) as packed:
        shutil.copyfileobj(src, packed, 1 << 20)
    size = lambda p: Path(p).stat().st_size / 1e6
    print(json.dumps(count, ensure_ascii=False, indent=1), f"\n{n} receitas, {sum(x['photo'] is not None for x in out)} com foto, {size(a.out):.0f} MB ({size(f'{a.out}.xz'):.0f} MB comprimido), {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
