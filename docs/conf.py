"""Documentação do FitRecipe. Montar: sphinx-build -W -b html docs docs/_build/docs-fitrecipe"""
project = "docs-fitrecipe"
author = "FitRecipe"
copyright = "2026, Emanuel Elias. Todos os direitos reservados. All rights reserved."
release = version = "5.1.0"
extensions = ["myst_parser", "sphinx.ext.autodoc", "sphinx.ext.viewcode"]
myst_enable_extensions = ["colon_fence", "attrs_block"]
myst_heading_anchors = 3
exclude_patterns = ["_build"]
language = "pt_BR"
html_theme = "furo"
html_title = "docs-fitrecipe"
html_static_path = ["_static"]
html_css_files = ["fitrecipe.css"]
html_favicon = "../src/fitrecipe/ui/icon.svg"
html_theme_options = {
    "light_css_variables": {"color-brand-primary": "#33132f", "color-brand-content": "#b3261e", "color-sidebar-background": "#fff4d1"},
    "dark_css_variables": {"color-brand-primary": "#ffc629", "color-brand-content": "#ff8a73"},
}
autodoc_member_order = "bysource"
autodoc_mock_imports = ["anthropic"]


def english_pages(app, error):
    """As páginas em inglês saem com o idioma certo, para leitores de tela e tradutores."""
    from pathlib import Path
    if error or app.builder.format != "html":
        return
    for page in Path(app.outdir, "en").glob("*.html"):
        text = page.read_text(encoding="utf-8")
        for old, new in (('lang="pt-BR"', 'lang="en"'), ('placeholder="Buscar"', 'placeholder="Search"'), ('aria-label="Buscar"', 'aria-label="Search"'), ('title="Índice"', 'title="Index"')):
            text = text.replace(old, new)
        page.write_text(text, encoding="utf-8")


def setup(app):
    app.connect("build-finished", english_pages)
