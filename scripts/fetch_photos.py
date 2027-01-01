"""Fotos de pratos do Open Images (Flickr, CC BY 2.0), com crédito. Uso: python scripts/fetch_photos.py

Lê data/reference/photo_choice.json, que diz quais fotos servem para cada prato de dishes.txt ("conjunto/código"),
e grava data/photos/*.webp e data/reference/photos.json. Os créditos do conjunto "train" estão num arquivo de 2,7 GB,
lido em pedaços sem ocupar disco; créditos já gravados em photos.json não são buscados de novo."""
import csv, io, json, re, unicodedata, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHOICE, OUT, PHOTOS = ROOT / "data/reference/photo_choice.json", ROOT / "data/reference/photos.json", ROOT / "data/photos"
IMAGE = "https://open-images-dataset.s3.amazonaws.com/{}.jpg"
CREDITS = {"train": "https://storage.googleapis.com/openimages/v6/oidv6-train-images-with-labels-with-rotation.csv",
           "validation": "https://storage.googleapis.com/openimages/2018_04/validation/validation-images-with-rotation.csv",
           "test": "https://storage.googleapis.com/openimages/2018_04/test/test-images-with-rotation.csv"}


def dishes():
    """(expressão, inglês, português, busca) de cada linha de dishes.txt."""
    for line in (ROOT / "data/reference/dishes.txt").read_text(encoding="utf-8").splitlines():
        if line and not line.startswith("#"):
            *rx, en, pt, query = line.split("|")
            yield rf"\b(?:{'|'.join(rx)})\b" if rx != ["."] else ".", en, pt, query


def credits(split, wanted):
    """Autor, página e licença de cada foto pedida. {código: linha}. Lê o arquivo em pedaços, ao mesmo tempo."""
    url, step, slack = CREDITS[split], 32 << 20, 8192
    with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60) as r:
        size = int(r.headers["Content-Length"])

    def part(start):
        ask = urllib.request.Request(url, headers={"Range": f"bytes={max(start - 1, 0)}-{min(start + step + slack, size) - 1}"})
        with urllib.request.urlopen(ask, timeout=120) as r:
            lines = r.read().split(b"\n")
        return lines[0] if start == 0 else b"", [x for x in lines if x[:16].decode("latin-1") in wanted]

    with ThreadPoolExecutor(8) as pool:
        parts = list(pool.map(part, range(0, size, step)))
    head = next(csv.reader([parts[0][0].decode()]))
    found = [dict(zip(head, next(csv.reader([x.decode("utf-8")])))) for _, lines in parts for x in lines]
    return {x["ImageID"]: x for x in found if x.get("Rotation") is not None}


def save(key, file, turn):
    """Baixa, desvira, recorta em 4:3 e grava em WebP."""
    from PIL import Image, ImageOps
    with urllib.request.urlopen(IMAGE.format(key), timeout=60) as r, Image.open(io.BytesIO(r.read())) as im:
        im = im.convert("RGB")
        if turn:
            im = im.rotate(turn, expand=True)
        ImageOps.fit(im, (720, 540), Image.LANCZOS).save(PHOTOS / file, "WEBP", quality=72, method=6)


def main():
    choice, kinds = json.loads(CHOICE.read_text(encoding="utf-8")), {en: (rx, pt) for rx, en, pt, _ in dishes()}
    known = {p["key"]: p for p in json.loads(OUT.read_text(encoding="utf-8"))["photos"]} if OUT.exists() else {}
    keys = list(dict.fromkeys(k for v in choice.values() for k in v))
    for split in CREDITS:
        ids = {k.split("/")[1] for k in keys if k.startswith(split + "/") and k not in known}
        for i, x in (credits(split, ids) if ids else {}).items():
            known[f"{split}/{i}"] = {"author": x["Author"].strip()[:80] or "Flickr", "license": "CC BY 2.0", "license_url": x["License"], "page": x["OriginalLandingURL"],
                                     "turn": float(x.get("Rotation") or 0)}
    PHOTOS.mkdir(parents=True, exist_ok=True)
    photos = []
    for n, key in enumerate((k for k in keys if k in known), 1):
        en = next(d for d, v in choice.items() if key in v)
        name = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", en).encode("ascii", "ignore").decode().lower()).strip("-")
        photos.append({**known[key], "id": n, "key": key, "file": f"{name}-{key[-6:]}.webp", "dish_en": en, "dish_pt": kinds[en][1]})
    todo = [p for p in photos if not (PHOTOS / p["file"]).exists()]
    with ThreadPoolExecutor(16) as pool:
        list(pool.map(lambda p: save(p["key"], p["file"], p["turn"]), todo))
    for old in PHOTOS.glob("*.webp"):
        if old.name not in {p["file"] for p in photos}:
            old.unlink()
    ids = {p["key"]: p["id"] for p in photos}
    OUT.write_text(json.dumps({"photos": photos, "dishes": [[rx, en, [ids[k] for k in choice[en] if k in ids]] for en, (rx, _) in kinds.items() if en in choice]},
                              ensure_ascii=False, indent=0), encoding="utf-8")
    print(len(photos), "fotos,", len(keys) - len(photos), "sem crédito (ficaram fora),", sum(p.stat().st_size for p in PHOTOS.glob("*.webp")) // 1_000_000, "MB")


if __name__ == "__main__":
    main()
