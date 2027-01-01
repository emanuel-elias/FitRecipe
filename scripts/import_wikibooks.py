"""Wikibooks Cookbook (CC BY-SA 4.0): receitas completas. Uso: python scripts/import_wikibooks.py enwikibooks-latest-pages-articles.xml.bz2

Baixe de https://dumps.wikimedia.org/enwikibooks/latest/"""
import bz2, html, json, re, sys, urllib.parse
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "data/normalized/wikibooks.jsonl"
PIC = re.compile(r"(?i)([^\[\]|=:\n{}]+\.(?:jpe?g|png))")
NOT_DISH = re.compile(r"(?i)5dots|icon|logo|commons|wiki|flag|map|symbol|nuvola|crystal|toque|clock")


def pages(path):
    page = None
    with bz2.open(path, "rt", encoding="utf-8") as fh:
        for line in fh:
            if "<page>" in line:
                page = []
            elif page is not None:
                page.append(line)
                if len(page) == 1 and "<title>Cookbook:" not in line:
                    page = None
                elif "</page>" in line:
                    text = "".join(page)
                    page = None
                    body = re.search(r"<text[^>]*>(.*?)</text>", text, re.S)
                    if body and "<redirect" not in text:
                        yield html.unescape(re.search("<title>Cookbook:(.*?)</title>", text)[1]), html.unescape(body[1])


def clean(s):
    s = re.sub(r"<!--.*?-->|<ref[^>/]*/>|<ref.*?</ref>", "", s, flags=re.S)
    s = re.sub(r"\{\{(?:convert|cvt)\|([^|}]+)\|([^|}]+)[^}]*\}\}", r"\1 \2", s, flags=re.I)
    s = re.sub(r"\{\{frac\|(\d+)\|(\d+)\|(\d+)\}\}", r"\1 \2/\3", s, flags=re.I)
    s = re.sub(r"\{\{frac\|(\d+)\|(\d+)\}\}", r"\1/\2", s, flags=re.I)
    for _ in range(3):
        s = re.sub(r"\{\{[^{}]*\}\}", "", s)
    s = re.sub(r"\[\[(?:File|Image):[^\]]*\]\]", "", s)
    s = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]*)\]\]", r"\1", s)
    s = re.sub(r"\[https?://\S+ ([^\]]*)\]", r"\1", s)
    s = re.sub(r"<[^>]+>|'{2,}", "", s)
    return re.sub(r"\s+", " ", s.replace("&nbsp;", " ")).strip()


def sections(text):
    parts = re.split(r"^=+\s*(.*?)\s*=+\s*$", text, flags=re.M)
    current = ""
    for title, body in zip(parts[1::2], parts[2::2]):
        t = clean(title).lower()
        if re.search(r"ingredient", t):
            current = "i"
        elif re.search(r"procedure|method|direction|preparation|instruction", t):
            current = "p"
        elif re.search(r"note|tip|variation|see also|reference|external|nutrition|equipment|history|serving", t):
            current = ""
        yield current, body


def servings(v):
    v = clean(v).lower()
    if re.search(r"\d\s*(?:g|ml|kg|l|cups?|oz|lb|liters?|litres?|inch|loa|pints?|quarts?|gallon)|\b(?:loaf|loaves|cakes?|jars?|bottles?|batch|cups?|pie)\b", v):
        return None
    m = re.search(r"(\d+)(?:\s*(?:-|–|to|or)\s*(\d+))?", v)
    if not m:
        return None
    n = (int(m[1]) + int(m[2] or m[1])) / 2
    return n if 1 <= n <= 60 else None


def minutes(v):
    v = clean(v).lower()
    if re.search(r"day|week|month|overnight", v):
        return None
    h = re.search(r"(\d+(?:\.\d+)?)\s*(?:-|–|to)?\s*(\d+(?:\.\d+)?)?\s*(?:h|hour)", v)
    m = re.search(r"(\d+)\s*(?:-|–|to)?\s*(\d+)?\s*(?:m|min)", v)
    t = (float(h[2] or h[1]) * 60 if h else 0) + (int(m[2] or m[1]) if m else 0)
    return round(t) or None


def recipe(title, text):
    box = re.search(r"\{\{\s*recipe\s*summary(.*?)\n\}\}|\{\{\s*recipe\s*summary([^{}]*)\}\}", text, re.S | re.I)
    if not box:
        return None
    raw = re.sub(r"\[\[[^\]]*\]\]", lambda m: m[0].replace("|", "\0"), box[1] or box[2] or "")
    info = {k.strip().lower(): v.replace("\0", "|") for k, _, v in (p.partition("=") for p in raw.split("|")) if v.strip()}
    n = servings(next((info[k] for k in ("servings", "yield") if k in info), ""))
    if not n:
        return None
    ing, steps = [], []
    for kind, body in sections(text):
        body = re.sub(r"\{\|.*?\|\}", lambda m, kind=kind: table(m[0]) if kind == "i" else "", body, flags=re.S)
        for line in body.splitlines():
            m = re.match(r"\s*([*#:]+)\s*(.+)", line)
            if m and kind:
                t = clean(m[2])
                if len(t) > 1 and not t.startswith("[[Category"):
                    (ing if kind == "i" else steps).append(t)
    if len(ing) < 2 or not steps:
        return None
    cats = " ".join([info.get("category", ""), *re.findall(r"\[\[Category:([^\]|]*)", text), *re.findall(r"\{\{([^{}|]*cuisine[^{}|]*)", text, re.I)])
    pic = next((p for p in (x.strip().lstrip(":") for x in PIC.findall(text)) if not NOT_DISH.search(p)), None)
    return {"slug": "wb-" + re.sub(r"\W+", "-", title.lower()), "title": re.sub(r"\s*\(.*?\)$|.*/", "", title) or title, "lang": "en", "servings": n,
            "minutes": minutes(info.get("time", "")), "context": [cats, " ".join(re.findall(r"(?i)cuisine of [\w ]+", text))], "photo": pic and pic.replace("_", " "), "category": clean(info.get("category", "")).replace(" recipes", "") or None,
            "keywords": re.sub(r"(?i)recipes?|cookbook|category", " ", cats), "ingredients": ing, "steps": steps, "source": "Wikibooks Cookbook",
            "url": "https://en.wikibooks.org/wiki/Cookbook:" + urllib.parse.quote(title.replace(" ", "_"), safe="/_(),'"),
            "license": "CC BY-SA 4.0", "author": "colaboradores do Wikibooks"}


def table(t):
    """Tabelas de ingredientes: a primeira coluna é o alimento; a segunda, a quantidade."""
    out = []
    for row in re.split(r"\n\|-[^\n]*", t):
        cells = [clean(re.sub(r"^[^|\[\]]*\|(?!\|)", "", c)) for c in re.split(r"\n\||\|\|", row)[1:]]
        cells = [c for c in cells if c]
        if len(cells) >= 2 and re.search(r"\d|[½¼¾⅓⅔⅛]", cells[1]) and not re.search(r"total|%", cells[0].lower()):
            out.append(f"* {cells[1]} {cells[0]}")
    return "\n" + "\n".join(out) + "\n"


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    seen = kept = 0
    with open(OUT, "w", encoding="utf-8") as out:
        for title, text in pages(sys.argv[1]):
            seen += 1
            r = recipe(title, text)
            if r:
                kept += 1
                out.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"{seen} páginas, {kept} receitas com porções, ingredientes e preparo")


if __name__ == "__main__":
    main()
