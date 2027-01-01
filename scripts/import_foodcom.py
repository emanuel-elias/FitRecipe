"""Índice do Food.com: nome, porções, nutrição, ingredientes (sem quantidades), autor e link. Uso: python scripts/import_foodcom.py recipes.parquet

Dados: https://www.kaggle.com/datasets/irkaal/foodcom-recipes-and-reviews (publicado como CC0 por quem reuniu os dados).
O texto do preparo, a descrição e as fotos são dos autores: não são copiados, a pessoa segue o link."""
import html, json, re, sys
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from scipy.optimize import nnls

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from fitrecipe.classify import _GLUTEN, _MEAT, fit_score  # noqa: E402
from fitrecipe import cuisines  # noqa: E402
from fitrecipe.nutrition import _to_float, match_food, matches, norm  # noqa: E402

OUT = ROOT / "data/normalized/foodcom.jsonl"
MIN_SCORE = 50
COLUMNS = {"kcal": "Calories", "protein": "ProteinContent", "carbs": "CarbohydrateContent", "fat": "FatContent", "fiber": "FiberContent",
           "sugar": "SugarContent", "satfat": "SaturatedFatContent", "sodium": "SodiumContent"}
CATEGORY = {"One Dish Meal": "Prato único", "Lunch/Snacks": "Almoço leve", "Breakfast": "Café da manhã", "Vegetable": "Vegetais", "Stew": "Ensopado", "Beans": "Feijões",
            "Curries": "Curry", "Steak": "Carnes", "Meat": "Carnes", "Pork": "Carnes", "Grains": "Grãos", "Breads": "Pães", "Yeast Breads": "Pães", "Quick Breads": "Pães",
            "Chowders": "Sopa", "Clear Soup": "Sopa", "Gumbo": "Sopa", "Dessert": "Sobremesa", "Smoothies": "Vitamina", "Shakes": "Vitamina", "Beverages": "Bebida",
            "Spreads": "Pastinha", "Salad Dressings": "Molho", "Sauces": "Molho", "Chicken Breast": "Frango", "Chicken": "Frango", "Poultry": "Aves"}
KEYS = ("kcal", "protein", "carbs", "fat", "fiber", "sugar", "satfat", "sodium")
SCALE = np.array([25, 2, 3, 1.5, 1, 2, .8, 150])
SMALL = {"salt", "black pepper", "spice", "oregano", "cinnamon", "baking powder", "vanilla", "yeast", "lemon zest"}
SPOON = {"olive oil", "oil", "sesame oil", "coconut oil", "butter", "margarine", "soy sauce", "fish sauce", "oyster sauce", "worcestershire sauce", "hot sauce",
         "vinegar", "mustard", "honey", "sugar", "brown sugar", "cornstarch", "lemon juice", "parmesan", "parsley", "tomato paste", "maple syrup", "ginger",
         "sesame seeds", "mayonnaise", "capers", "molasses", "cocoa", "wine", "ketchup"}


def guess(food, q):
    """Peso provável quando a fonte dá a quantidade sem a unidade."""
    if q > 20:
        return q if q > 60 else q * 28.35
    if food["name"] in SMALL:
        return q * 5 * (food["cup"] or 120) / 240
    if food["name"] in SPOON:
        return q * 15 * (food["cup"] or 240) / 240
    if set("mfs") & set(food["flags"]):
        return q * 28.35 if q > 5 else q * 453.6
    return q * (food["each"] if food["each"] >= 10 else food["cup"] or 100)


def typical(food):
    """Peso comum por porção, para quando nem a quantidade é confiável."""
    f = food["flags"]
    if food["name"] in SMALL:
        return 1
    if food["name"] in SPOON:
        return 8
    if set("mfs") & set(f):
        return 110 if food["protein"] > 8 else 100
    if "d" in f:
        return 25 if food["kcal"] > 150 else 70
    return 45 if food["kcal"] > 250 else 60


def weights(foods, qty, per, servings):
    """Pesos por porção que explicam a nutrição publicada e ficam perto dos prováveis (mínimos quadrados não negativos)."""
    prior = np.array([guess(f, q) / servings for f, q in zip(foods, qty)] if qty else [typical(f) for f in foods])
    A = np.array([[f[k] / 100 for f in foods] for k in KEYS]) / SCALE[:, None]
    b = np.array([per[k] for k in KEYS]) / SCALE
    ridge = np.diag(.6 / (prior * .7 + 3))
    g, _ = nnls(np.vstack([A, ridge]), np.concatenate([b, ridge @ prior]))
    miss = np.abs(A @ g - b)[:4].max()
    return g, miss


def minutes(v):
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:\d+S)?", v or "")
    t = sum(int(x or 0) * k for x, k in zip(m.groups(), (1440, 60, 1))) if m else 0
    return t if 0 < t <= 1440 else None


def convert(r):
    per = {k: r[c] for k, c in COLUMNS.items()}
    n, parts = r["RecipeServings"], [html.unescape(p) for p in r["RecipeIngredientParts"] or [] if p]
    if not n or not 1 <= n <= 12 or 0 < (r["AggregatedRating"] or 0) < 4 or len(parts) < 2 or None in per.values():
        return None
    k = per["kcal"]
    if not 80 <= k <= 900 or abs(4 * per["protein"] + 4 * per["carbs"] + 9 * per["fat"] - k) / k > .15 or fit_score(per) < MIN_SCORE:
        return None
    tags = [t for t in r["Keywords"] or [] if t]
    if r["RecipeCategory"]:
        tags.insert(0, r["RecipeCategory"])
    title = re.sub(r"\s+", " ", html.unescape(html.unescape(r["Name"]))).strip()
    where = cuisines.find(title, tags)
    if re.search(r"(?i)\b(dogs?|doggie|puppy|cats?|kitty|pets?|play ?dough|bird feeder)\b(?!s? ?in)", title):
        return None
    foods = [match_food(norm(p)) for p in parts]
    raw = r["RecipeIngredientQuantities"] or []
    # Em boa parte da base falta algum ingrediente: as duas listas têm tamanhos diferentes.
    whole = len(raw) == len(r["RecipeIngredientParts"])
    qty = [_to_float(re.sub(r"\s*-.*", "", (q or "1").replace("⁄", "/")).strip() or "1") for q in raw] if whole else None
    grams, margin, known = None, None, [i for i, f in enumerate(foods) if f]
    if len(known) >= .7 * len(parts):
        g, miss = weights([foods[i] for i in known], [qty[i] for i in known] if qty else None, per, n)
        grams = [0.0] * len(parts)
        for i, x in zip(known, g):
            grams[i] = round(float(x * n), 1)
        # Folga exigida para dizer "rica em": medida escondendo as unidades de 666 receitas do Wikibooks (ver README).
        if len(known) >= .85 * len(parts):
            margin = 1.2 if qty and miss <= 2.5 else 1.4 if not qty and miss <= 1 else None
    # O preparo não é publicado, mas serve para achar ingrediente que falta na lista antes de afirmar uma restrição.
    method = norm(" ".join(r["RecipeInstructions"] or []))
    also = "".join(sorted({c for _, _, f, _ in matches(method) for c in f["flags"]} | ({"g"} if _GLUTEN.search(method) else set())
                          | ({"m"} if _MEAT.search(method) else set())))
    rid = int(r["RecipeId"])
    slug = re.sub(r"[^a-z0-9]+", "-", norm(title)).strip("-")
    return {"slug": f"fc-{rid}", "title": title, "lang": "en", "servings": n, "minutes": minutes(r["TotalTime"]),
            "cuisines": where,
            "category": CATEGORY.get(r["RecipeCategory"]), "keywords": " ".join(t for t in tags if t != "Lunch/Snacks"), "also": also, "ingredients": parts, "grams": grams, "steps": [], "partial": True, "whole": whole, "margin": margin,
            "nutrition": per, "source": "Food.com", "url": f"https://www.food.com/recipe/{slug}-{rid}", "author": r["AuthorName"],
            "rating": r["AggregatedRating"], "reviews": r["ReviewCount"], "license": "dados e link"}


def main():
    cols = ["RecipeId", "Name", "AuthorName", "TotalTime", "RecipeCategory", "Keywords", "RecipeIngredientQuantities", "RecipeIngredientParts",
            "AggregatedRating", "ReviewCount", "RecipeInstructions", "RecipeServings", *COLUMNS.values()]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    kept = weighed = 0
    with open(OUT, "w", encoding="utf-8") as out:
        for batch in pq.ParquetFile(sys.argv[1]).iter_batches(20000, columns=cols):
            for r in batch.to_pylist():
                try:
                    x = convert(r)
                except ValueError:  # quantidade que não é número
                    continue
                if x:
                    kept += 1
                    weighed += x["margin"] is not None
                    out.write(json.dumps(x, ensure_ascii=False) + "\n")
    print(f"{kept} receitas, {weighed} com cálcio, vitamina D e B12 estimados")


if __name__ == "__main__":
    main()
