"""Índices públicos de receitas da web: nome, porções, nutrição, ingredientes (sem medidas), autor e link.

Uso: python scripts/import_web.py --allrecipes recipe.csv --openrecipes recipeitems.json.gz --indian IndianFoodDatasetCSV.csv

- Allrecipes: https://huggingface.co/datasets/Shengtao/recipe (MIT, de quem reuniu os dados), com a nutrição publicada.
- Open Recipes: https://huggingface.co/datasets/napsternxg/openrecipes-20170107-061401-recipeitems (CC BY 3.0, Fictive Kin).
- Archana's Kitchen: https://www.kaggle.com/datasets/sukhmandeepsinghbrar/indian-food-dataset (CC0, de quem reuniu os dados).

O preparo, a descrição e as fotos são dos autores: não são copiados, a pessoa segue o link. Nas duas últimas a nutrição é
estimada pelas medidas, e só entra a receita em que todo ingrediente foi reconhecido e pesado."""
import argparse, collections, csv, gzip, html, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fitrecipe import cuisines  # noqa: E402
from fitrecipe.classify import fit_score  # noqa: E402
from fitrecipe.nutrition import analyse, match_food, norm, parse  # noqa: E402

OUT, MIN_SCORE = ROOT / "data/normalized/web.jsonl", 50
# Sites do Open Recipes que ainda existem com o mesmo endereço por receita. O Allrecipes já vem do arquivo próprio.
SITES = {"bbcfood": "BBC Food", "bbcgoodfood": "BBC Good Food", "epicurious": "Epicurious", "jamieoliver": "Jamie Oliver", "lovefood": "Lovefood", "williamssonoma": "Williams Sonoma",
         "smittenkitchen": "Smitten Kitchen", "cookincanuck": "Cookin' Canuck", "steamykitchen": "Steamy Kitchen", "thepioneerwoman": "The Pioneer Woman", "aspicyperspective": "A Spicy Perspective",
         "101cookbooks": "101 Cookbooks", "naturallyella": "Naturally Ella", "bonappetit": "Bon Appétit", "cookieandkate": "Cookie and Kate", "elanaspantry": "Elana's Pantry",
         "pickypalate": "Picky Palate", "seriouseats": "Serious Eats", "browneyedbaker": "Brown Eyed Baker", "foodnetwork": "Food Network"}
INDIA = {"Italian": "it", "Mexican": "mx", "Thai": "th", "Chinese": "cn", "French": "fr", "Greek": "gr", "Japanese": "jp", "Vietnamese": "vn", "Pakistani": "pk", "Indonesian": "id", "Nepalese": "np",
         "Cantonese": "cn", "Sichuan": "cn", "Hunan": "cn", "American": "us", "British": "gb", "Malaysian": "my", "Korean": "kr", "Sri Lankan": "lk"}
NOT_INDIA = re.compile(r"Continental|Fusion|Asian|Middle|Mediterr|European|African|World|Arab|Caribbean|Jewish|Burmese|Singapore")
UNIT = (r"(?:cups?|tablespoons?|tbsps?|tbs|teaspoons?|tsps?|ounces?|oz|fl|fluid|pounds?|lbs?|grams?|g|kg|ml|cl|l|lit(?:er|re)s?|pints?|quarts?|gallons?|inch(?:es)?|cans?|tins?|jars?|packages?|packets?|packs?|pkgs?|bags?|box(?:es)?|bottles?|"
        r"containers?|cartons?|envelopes?|bunch(?:es)?|heads?|slices?|pieces?|sticks?|stalks?|ribs?|sprigs?|handfuls?|pinch(?:es)?|dash(?:es)?|large|medium|small|extra-large|whole|heaped|heaping|scant|level|big|knob|splash|drizzle|"
        r"few|good|generous|about|approximately|some|a|an|of|x|each|pouch(?:es)?|-)")
LEAD = re.compile(rf"^(?:[\d\s./⁄½⅓⅔¼¾⅛⅜⅝⅞⅕⅙–+-]|{UNIT}(?![a-z'-]))+", re.I)
TAIL = re.compile(r"(?i)\s*(?: - |–|;|:| or (?!more)|\bfor (?:the|serving|garnish|dusting|frying|greasing|rolling|brushing)\b|\bto (?:taste|serve|garnish|finish)\b|\bas (?:needed|required)\b|\bat room temp|\bcut in|\bplus\b|\bif \b|\bsuch as\b|\boptional\b).*$")
PREP = re.compile(r"(?i)\b(?:freshly|finely|roughly|thinly|coarsely|lightly|thickly|well|very|good[- ]quality|free[- ]range|organic|drained|rinsed|peeled|seeded|deseeded|trimmed|washed|beaten|softened|melted|divided|packed|toasted|halved|quartered|"
                  r"crumbled|pitted|stemmed|cored|torn|store-bought|homemade|your favorite|ripe|uncooked|prepared|chilled|warm|cold|hot(?= water)|boiling|lukewarm)\b")


BARE = re.compile(r"(?:fresh|red|green|white|black|yellow|dried|cooked|frozen|ground|chopped|sliced|boneless|skinless|extra|light|dark| )+")
NOT_FOOD = re.compile(r"(?i)toothpick|aluminum foil|skewer|parchment|water to cover|cooking twine|paper liners")


def name(line):
    """'2 (14 ounce) cans diced tomatoes, drained' -> 'diced tomatoes'. None quando sobra algo que não parece um nome."""
    s = re.sub(r"\([^)]*\)?", " ", html.unescape(line)).replace("’", "'")
    parts = [x for x in TAIL.sub("", LEAD.sub("", re.sub(r"\s+", " ", s).strip())).split(",") if x.strip()]
    if not parts:
        return None
    s = next((x for x in parts if match_food(norm(x))), parts[0])  # "cooked, peeled shrimp": o alimento vem depois da vírgula
    s = re.sub(r"\s+", " ", PREP.sub(" ", s)).strip(" -.*/&")
    s = re.sub(r"^(?:and|or|with|%|tb\.|tsp\.)\s+", "", s.lower())
    s = re.sub(r"^(cloves?|bulbs?|fillets?|strips|sheets|cubes?|leaves|drops) (?:of )?(.+)$", lambda m: f"{m[2]} {m[1]}", s)
    if BARE.fullmatch(s):
        return None
    return s if 2 < len(s) <= 45 and not re.search(r"\d|http", s) else None


def lines(raw):
    return [x for x in (re.sub(r"\s+", " ", x).strip(" *•-") for x in raw) if x and not x.endswith(":") and not NOT_FOOD.search(x)]


def minutes(text):
    m = re.findall(r"(\d+)\s*(d|h|m)", (text or "").lower())
    t = sum(int(n) * {"d": 1440, "h": 60, "m": 1}[u] for n, u in m)
    return t if 0 < t <= 1440 else None


def servings(text):
    m = re.search(r"(?i)(?:serves|servings?|makes|yields?|for)?\D{0,12}?(\d+)(?:\s*(?:-|–|to|or)\s*(\d+))?\s*(.*)", text or "")
    if not m or re.match(r"(?i)\s*(?:dozen|cups?|cookies|bars|ounces|oz|ml|g\b|l\b|quart|loa|inch|jars?|muffins|pints?|tbsp|tablespoons)", m[3]):
        return None
    n = round((int(m[1]) + int(m[2] or m[1])) / 2)
    return n if 1 <= n <= 12 else None


def record(slug, title, n, raw, nutrition=None, **more):
    """Linha pronta, ou o motivo de ficar fora."""
    raw = lines(raw)
    names = [name(x) for x in raw]
    title = re.sub(r"\s+", " ", html.unescape(html.unescape(title))).strip()
    if not n or len(raw) < 2 or not 4 <= len(title) <= 90 or None in names:
        return "sem porções ou lista ilegível"
    a = analyse(tuple(raw), n)
    grams = [parse(x)[1] for x in raw]
    per = nutrition or a["per_serving"]
    if not nutrition and (not a["all_recognised"] or a["coverage"] < 1 or not per or parse_fat(raw, grams, n)):
        return "ingrediente sem peso conhecido"
    k = per["kcal"]
    if not 80 <= k <= 900 or abs(4 * per["protein"] + 4 * per["carbs"] + 9 * per["fat"] - k) / k > .2 or fit_score(per) < MIN_SCORE:
        return "fora do corte fitness"
    same = a["per_serving"] and abs(a["per_serving"]["kcal"] - k) / k < .25
    return {"slug": slug, "title": title, "lang": "en", "servings": n, "ingredients": names, "grams": [g or 0.0 for g in grams] if None not in grams else None, "steps": [], "partial": True, "whole": True,
            "margin": 1.2 if same else None, "nutrition": nutrition, "license": "dados e link", **more}


def parse_fat(raw, grams, n):
    """Óleo de fritura por imersão: a maior parte não é comida, e a estimativa erraria."""
    return any(re.search(r"\b(oil|lard|shortening)\b", x.lower()) and (re.search(r"(?i)fry", x) or (g or 0) / n > 30) for x, g in zip(raw, grams))


def allrecipes(path):
    num = lambda r, k: float(r[k]) if r[k] else 0.0
    for r in csv.DictReader(open(path, encoding="utf-8")):
        if not r["calories"] or not r["servings"] or float(r["rating"] or 5) < 4:
            continue
        per = {"kcal": num(r, "calories"), "protein": num(r, "protein_g"), "carbs": num(r, "carbohydrates_g"), "fat": num(r, "fat_g"), "fiber": num(r, "dietary_fiber_g"), "sugar": num(r, "sugars_g"),
               "satfat": num(r, "saturated_fat_g"), "sodium": num(r, "sodium_mg")}
        n, hint = int(float(r["servings"])), r["category"].replace("-", " ")
        yield record("ar-" + re.search(r"/recipe/(\d+)", r["url"])[1], r["title"], n if n <= 12 else None, r["ingredients"].split(" ; "), per, url=r["url"], author=r["author"], source="Allrecipes", minutes=minutes(r["total_time"]),
                     keywords=hint, reviews=int(float((r["rating_count"] or "0").replace(",", ""))), cuisines=cuisines.find(r["title"], hint.split()))


def openrecipes(path):
    for line in gzip.open(path, "rt", encoding="utf-8"):
        r = json.loads(line)
        # No BBC Good Food, números altos eram envios de leitores, que saíram do ar.
        if r.get("source") not in SITES or not r.get("name") or not r.get("ingredients") or re.search(r"recipes/\d{6,}", r["url"]):
            continue
        t = [minutes(r.get(k)) for k in ("prepTime", "cookTime")]
        yield record("or-" + r["_id"]["$oid"][-10:], r["name"], servings(r.get("recipeYield")), r["ingredients"].split("\n"), url=r["url"].split("?")[0], source=SITES[r["source"]], author=None,
                     minutes=minutes(r.get("totalTime")) or sum(x or 0 for x in t) or None, keywords=r.get("recipeCategory") or "", cuisines=cuisines.find(r["name"], ()))


def indian(path):
    for r in csv.DictReader(open(path, encoding="utf-8-sig")):
        title = re.sub(r"(?i)\s*\brecipes?\b(?=\s*(?:-|\(|$))", "", r["TranslatedRecipeName"]).strip()
        if not r["TranslatedIngredients"] or not title.isascii():
            continue
        place = r["Cuisine"].replace("\ufeff", "").replace(" Recipes", "").strip()
        where = [INDIA[place]] if place in INDIA else cuisines.find(title, ()) if NOT_INDIA.search(place) else ["in"]
        t = int(r["TotalTimeInMins"] or 0)
        yield record("ak-" + r["Srno"], title, int(r["Servings"]) if r["Servings"].isdigit() and 1 <= int(r["Servings"]) <= 12 else None, re.split(r",(?! )", r["TranslatedIngredients"]),
                     url=r["URL"].replace("http://", "https://"), source="Archana's Kitchen", author=None, minutes=t if 0 < t <= 1440 else None, keywords=f"{r['Course']} {r['Diet']}", cuisines=where)


def main():
    ap = argparse.ArgumentParser()
    for k in ("allrecipes", "openrecipes", "indian"):
        ap.add_argument("--" + k)
    a, count = ap.parse_args(), collections.Counter()
    seen = set()
    with open(OUT, "w", encoding="utf-8") as out:
        for read, path in ((allrecipes, a.allrecipes), (indian, a.indian), (openrecipes, a.openrecipes)):
            for r in read(path) if path else ():
                if isinstance(r, str):
                    count[f"{read.__name__}: {r}"] += 1
                elif r["url"] not in seen:
                    seen.add(r["url"])
                    count[r["source"]] += 1
                    out.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(json.dumps(count, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
