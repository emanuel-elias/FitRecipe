"""Monta a documentação: inglês na raiz e português em pt/. Uso: python docs/build.py [pasta de saída]"""
import subprocess
import sys
from pathlib import Path

DOCS = Path(__file__).resolve().parent
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else DOCS / "_build/docs-fitrecipe").resolve()

for source, language, target in (("en", "en", OUT), ("pt", "pt_BR", OUT / "pt")):
    command = [sys.executable, "-m", "sphinx", "-W", "-q", "-b", "html", "-c", DOCS, "-d", DOCS / "_build/cache" / source, "-D", f"language={language}", DOCS / source, target]
    if subprocess.call([str(x) for x in command]):
        sys.exit(1)

# Os links antigos, em en/, levam à página nova.
(OUT / "en").mkdir(exist_ok=True)
for page in (DOCS / "en").glob("*.md"):
    (OUT / "en" / f"{page.stem}.html").write_text(f'<!doctype html><meta charset="utf-8"><title>FitRecipe</title><meta http-equiv="refresh" content="0;url=../{page.stem}.html"><a href="../{page.stem}.html">FitRecipe</a>', encoding="utf-8")
print(f"{OUT / 'index.html'}")
