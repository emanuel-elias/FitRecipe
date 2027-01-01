"""Compila data/reference/foods.txt + USDA SR28 (domínio público) em foods.json (valores por 100 g)."""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from fitrecipe.nutrients import MICRO, NUTRIENTS  # noqa: E402
from ingredients_pt import ingredient_pt  # noqa: E402
REF = ROOT / "data/reference"
# O USDA SR28 não tem polpa de açaí. Valores por 100 g da TACO (Unicamp), "Açaí, polpa, congelada"; a gordura saturada é estimada em 25% da gordura.
OTHER = {"acai": dict(usda="TACO", kcal=58, protein=.8, fat=3.9, carbs=6.2, fiber=2.6, sugar=0, sodium=5.2, satfat=1, calcium=35.2, magnesium=17, manganese=6.2,
                      phosphorus=16.4, iron=.4, potassium=123.6, copper=.2, zinc=.3, b6=.1)}


def num(x):
    return float(x) if x else 0.0


def glycemic():
    """data/reference/glycemic.txt: alimento -> índice glicêmico."""
    out = {}
    for line in open(REF / "glycemic.txt", encoding="utf-8"):
        if line[0] in "=~":
            out.update({m[1].strip(): int(m[2]) for m in re.finditer(r"([^|]+?) (\d+)(?:\||$)", line[1:].strip())})
    return out


def main():
    gi = glycemic()
    usda = [l.rstrip("\r\n").split("^") for l in open(REF / "usda_sr28_abbrev.txt", encoding="latin-1")]
    foods, seen = [], {}
    for line in open(REF / "foods.txt", encoding="utf-8"):
        if line.startswith("#") or not line.strip():
            continue
        aliases, rx, cup, each, flags = line.rstrip("\n").split("|")
        row = next((r for r in usda if re.search(rx, r[1].strip("~"))), None)
        if row is None:
            sys.exit(f"sem correspondência USDA: {aliases} ({rx})")
        aliases = list(dict.fromkeys(aliases.split(";")))
        for a in aliases:
            if seen.get(a, aliases[0]) != aliases[0]:
                sys.exit(f"alias repetido: {a} em {aliases[0]} e {seen[a]}")
            seen[a] = aliases[0]
        foods.append({
            "name": aliases[0], "pt": ingredient_pt(aliases[0]) or aliases[-1], "aliases": aliases, "usda": row[0].strip("~"),
            "cup": num(cup), "each": num(each), "flags": flags.strip(),
            "kcal": num(row[3]), "protein": num(row[4]), "fat": num(row[5]), "carbs": num(row[7]),
            "fiber": num(row[8]), "sugar": num(row[9]), "sodium": num(row[15]), "satfat": num(row[-9]),
            **{k: num(row[NUTRIENTS[k]["column"]]) for k in MICRO}, "gi": gi.pop(aliases[0], None),
        })
        if aliases[0] in OTHER:
            foods[-1].update({**dict.fromkeys(MICRO, 0.0), **OTHER[aliases[0]]})
    if gi:
        sys.exit(f"índice glicêmico sem alimento: {list(gi)}")
    (ROOT / "src/fitrecipe/foods.json").write_text(json.dumps(foods, ensure_ascii=False, indent=0), encoding="utf-8")
    print(len(foods), "alimentos,", len(seen), "nomes")


if __name__ == "__main__":
    main()
