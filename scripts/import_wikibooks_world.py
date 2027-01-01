"""Livros de receitas do Wikibooks em outros idiomas (CC BY-SA 4.0). Uso: python scripts/import_wikibooks_world.py es=eswikibooks.xml.bz2 fr=...

Baixe de https://dumps.wikimedia.org/<idioma>wikibooks/latest/. O texto sai no idioma original; scripts/translate.py faz o PT e o EN."""
import bz2, html, json, re, sys, urllib.parse
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "data/normalized/world.jsonl"
N = r"(\d+(?:[.,]\d+)?)(?:\s*(?:-|–|a|à|o|ou|of|bis|до|tot)\s*(\d+))?"
LANG = {  # prefixo das páginas, título dos ingredientes, do preparo, porções, campos de tempo e de porções das caixas
    "pt": (r"Livro de [rR]eceitas/", r"ingrediente", r"preparo|modo de|prepara[cç][aã]o",
           rf"(?:serve|rende|rendimento|por[cç][oõ]es)\D{{0,12}}{N}(?!\d* ?(?:biscoit|unidade|min|g\b))|{N} (?:pessoas|por[cç][oõ]es)", r"tempo", r"por[cç][oõ]es"),
    "es": (r"Artes culinarias/Recetas/", r"ingrediente", r"procedimiento|preparaci[oó]n|elaboraci[oó]n",
           rf"(?:para|raciones|comensales)\s*:?\s*{N} (?:personas|raciones|porciones|comensales)", r"tiempo", r"comensales"),
    "fr": (r"[Ll]ivre de [cC]uisine/", r"ingr[eé]dient", r"pr[eé]paration|r[eé]alisation|recette|cuisson", rf"{N}\s*(?:personnes|parts|portions|convives)", r"temps", r"personnes|parts"),
    "de": (r"Kochbuch/ ?", r"zutaten", r"zubereitung", rf"{N}\s*(?:personen|portionen|port\.|pers\.)", r"zubereitungszeit|zeitbedarf", r"portionen|personen"),
    "it": (r"Libro di cucina/Ricette/", r"ingredienti", r"preparazione|procedimento", rf"{N}\s*(?:persone|porzioni)", r"tempo", r"persone|porzioni"),
    "nl": (r"Kookboek/", r"ingredi[eë]nt", r"bereiding|werkwijze", rf"{N}\s*(?:personen|porties|p\.)", r"tijd", r"porties"),
    "ru": (r"Рецепт:", r"ингредиент|состав|продукт", r"рецепт|приготовлен|способ", rf"{N}\s*(?:порци|персон|человек)", r"время", r"порций"),
}
UNITS = {"de": [(r"\bEL\b", "Esslöffel"), (r"\bTL\b", "Teelöffel"), (r"\bPck?\.?\b", "Packung"), (r"\bn\.B\.", "nach Bedarf")],
         "ru": [(r"\bст\.\s*л(?:ож\w*)?\.?", "столовых ложек"), (r"\bч\.\s*л(?:ож\w*)?\.?", "чайных ложек"), (r"\bшт\.?", "штук"), (r"\bгр?\.", "г")],
         "fr": [(r"\bc(?:uill[eè]re?s?|\.)?\.? ?à ?(?:s\.|soupe)", "cuillères à soupe"), (r"\bc(?:uill[eè]re?s?|\.)?\.? ?à ?(?:c\.|caf[eé])", "cuillères à café")],
         "es": [(r"\bcuch(?:\.|da\.?)", "cucharadas"), (r"\bcdtas?\.?", "cucharaditas"), (r"\bcdas?\.?", "cucharadas")], "nl": [(r"\bel\b", "eetlepels"), (r"\btl\b", "theelepels")]}
PIC = re.compile(r"(?i)([^\[\]|=:\n{}]+\.(?:jpe?g|png))")
NOT_DISH = re.compile(r"(?i)\d\s*o?5dots|icon|logo|commons|wiki|flag|bandiera|bandera|drapeau|flagge|map|symbol|nuvola|crystal|stub|1v5|2v5|3v5|4v5|5v5|chef|toque|clock|star")


def pages(path, prefix):
    page = None
    with bz2.open(path, "rt", encoding="utf-8") as fh:
        for line in fh:
            if "<page>" in line:
                page = []
            elif page is not None:
                page.append(line)
                if len(page) == 1 and not re.search(rf"<title>{prefix}", line):
                    page = None
                elif "</page>" in line:
                    text, page = "".join(page), None
                    body = re.search(r"<text[^>]*>(.*?)</text>", text, re.S)
                    if body and "<redirect" not in text:
                        yield html.unescape(re.search("<title>(.*?)</title>", text)[1]), html.unescape(body[1])


def _tpl(m):
    """{{ing|Huevo|clara de huevo}} vira o texto que a pessoa lê: o último campo sem '='."""
    parts = m[1].split("|")
    said = [p for p in parts[1:] if "=" not in p]
    if len(parts[0]) > 24 or not said:
        named = re.search(r"p=([^|]+)", m[1])
        return named[1] if named and not said else ""
    return said[-1]


def clean(s):
    s = re.sub(r"<!--.*?-->|<ref[^>/]*/>|<ref.*?</ref>|<gallery.*?</gallery>", "", s, flags=re.S)
    s = re.sub(r"\[\[(?:File|Image|Archivo|Imagen|Fichier|Datei|Bild|Bestand|Afbeelding|Immagine|Файл|Изображение|Ficheiro|Imagem)\s*:(?:[^\[\]]|\[\[[^\]]*\]\])*\]\]", "", s, flags=re.I)
    s = re.sub(r"\{\{(?:unit[eé]|unidad)\|([^|}]+)\|?([^|}]*)[^}]*\}\}", r"\1 \2", s, flags=re.I)
    s = re.sub(r"\{\{(?:frac|fraction)\|(\d+)\|(\d+)\}\}", r"\1/\2", s, flags=re.I)
    for _ in range(3):
        s = re.sub(r"\{\{([^{}]*)\}\}", _tpl, s)
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"\[https?://\S+ ?([^\]]*)\]", r"\1", s)
    s = re.sub(r"<[^>]+>|'{2,}|__\w+__", "", s)
    return re.sub(r"\s+", " ", s.replace("&nbsp;", " ").replace("\u200e", "")).strip(" ;")


def box(text):
    """Campos das caixas de receita ({{Infobox recept|Porties=2|...}})."""
    out = {}
    for k, v in re.findall(r"^\s*\|\s*([^=|\n]{2,40}?)\s*=[ \t=]*([^\n]*)", text, re.M):
        out.setdefault(k.lower(), re.sub(r"<!--.*?(?:-->|$)", "", v).strip())
    return out


def number(m):
    g = [float(x.replace(",", ".")) for x in m.groups() if x]
    return sum(g[:2]) / len(g[:2]) if g else None


def minutes(v):
    v = v.lower().replace(",", ".")
    h = re.search(r"(\d+(?:\.\d+)?)\s*(?:h|uur|uren|stund|std|ora|ore|час)", v)
    m = re.search(r"(\d+)\s*(?:'|m[ií]n|мин)", v)
    t = (float(h[1]) * 60 if h else 0) + (int(m[1]) if m else 0)
    return round(t) if 0 < t <= 1440 else None


def recipe(lang, title, text):
    prefix, r_ing, r_how, r_serv, r_time, r_box = LANG[lang]
    name = re.sub(rf"^{prefix}", "", title).strip(" /")
    if "/" in name or re.match(r"(?i)[ií]ndice|index|recepten|_|vorlage|navig", name):
        return None
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(rf"^\s*\|\s*({r_ing}\w*|{r_how})\s*=", r"\n== \1 ==\n", text, flags=re.M | re.I)
    info = box(text)
    n = None
    for k, v in info.items():
        if re.fullmatch(r_box, k) and (m := re.match(rf"\D{{0,14}}{N}\s*(\w*)", v)) and not re.match(r"(?i)krok|stuk|штук|unid|g$|kg|ml|cl", m[3] or ""):
            n = number(re.match(rf"\D{{0,14}}{N}", v))
            break
    if not n and (m := re.search(r_serv, text.replace("'''", ""), re.I)):
        n = number(m)
    if not n or not 1 <= n <= 40:
        return None
    ing, steps, prose, kind = [], [], [], ""
    for line in text.splitlines():
        head = re.match(r"\s*(?:=+\s*(.+?)\s*=+|[:;]*\s*'''?\s*([^']{3,60}?):?\s*'''?:?|;\s*([^:]{3,40}))\s*$", line)
        if head and (t := clean(next(g for g in head.groups() if g))):
            if re.search(r_ing, t, re.I):
                if ing and steps + prose:
                    break  # segunda versão do prato na mesma página
                kind = "i"
                continue
            if re.search(r_how, t, re.I) and ing:
                kind = "p"
                continue
            if head[1] and not (kind == "i" and not ing):
                kind = "" if kind == "p" and steps + prose else kind
                if re.search(r"(?i)varia|tip|not|consej|conseil|consigli|anmerk|warn|geschicht|histori|storia|примеч|см\.|voir|v[eé]ase|bron|tabla|nutri|besteck|utens|ustens|küchen|benodigd", t):
                    kind = ""
            if head[1]:
                continue
        m = re.match(r"\s*([*#:]+)\s*(.+)", line)
        t = clean(m[2] if m else line)
        for rx, to in UNITS.get(lang, []):
            t = re.sub(rx, to, t)
        if kind == "i":  # "сливки: 200 г" -> "200 г сливки"
            t = re.sub(r"^([^:\d]{3,60}):\s*(\d.*)$", r"\2 \1", t)
        if len(t) < 2 or re.match(r"(?i)(categor|kategor|catégor|категор)|[|{}!]", t):
            continue
        if kind == "i" and m:
            ing.append(re.sub(r"\s*(?:--|[;,.])\s*$", "", t))
        elif kind == "p":
            (steps if m else prose).append(t)
    steps = steps if len(steps) >= 2 else [s for s in prose + steps if len(s) > 15]
    if not 2 <= len(ing) <= 40 or not steps:
        return None
    pic = next((p for p in (x.strip().lstrip(":") for x in PIC.findall(text)) if not NOT_DISH.search(p)), None)
    cats = re.findall(r"\[\[(?:Categor[ií]a|Kategorie|Cat[eé]gorie|Categorie|Категория|Categoria):([^\]|]*)", text)
    extra = [info[k] for k in ("кухня", "kategorie", "categorie", "категория", "categoria") if info.get(k)]
    links = re.findall(r"\[\[[^\]|]*(?:keuken|k[uü]che|cuisine|cucina|cocina|кухн)[^\]]*\]\]", text, re.I)
    intro = clean(re.split(r"\n==", re.sub(r"\{\{(?:[^{}]|\{\{[^{}]*\}\})*\}\}", "", text))[0])[:240]
    when = next((v for k, v in info.items() if re.search(r_time, k) and v), "")
    space = "Рецепт:" if lang == "ru" else ""
    return {"slug": f"w{lang}-" + re.sub(r"\W+", "-", name.lower()).strip("-"), "title": re.sub(r"\s*\([^)]*\)$", "", name).replace("_", " "), "lang": lang, "servings": n,
            "minutes": minutes(when), "context": [clean(x) for x in [*extra, *cats, *links][:8]], "intro": intro, "ingredients": ing, "steps": steps[:40],
            "photo": pic and pic.replace("_", " "), "source": f"Wikibooks ({lang})",
            "url": f"https://{lang}.wikibooks.org/wiki/" + urllib.parse.quote(title.replace(" ", "_"), safe="/_(),':" if space else "/_(),'"),
            "license": "CC BY-SA 4.0", "author": "Wikibooks"}


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as out:
        for arg in sys.argv[1:]:
            lang, path = arg.split("=", 1)
            seen = kept = 0
            for title, text in pages(path, LANG[lang][0]):
                seen += 1
                r = recipe(lang, title, text)
                if r:
                    kept += 1
                    out.write(json.dumps(r, ensure_ascii=False) + "\n")
            print(f"{lang}: {seen} páginas, {kept} receitas com porções, ingredientes e preparo", flush=True)


if __name__ == "__main__":
    main()
