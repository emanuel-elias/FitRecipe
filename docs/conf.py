"""Documentação do FitRecipe, em inglês (docs/en) e português (docs/pt). Montar as duas: python docs/build.py"""
from pathlib import Path

PAGES = {  # inglês: português
    "index": "index", "start": "comecar", "using": "usar", "accessibility": "acessibilidade", "accounts": "contas", "app": "aplicativo", "solution": "solucao",
    "architecture": "arquitetura", "models": "modelos", "collection": "acervo", "deploy": "publicar", "api": "api", "code": "codigo",
}
project = "FitRecipe"
author = "Emanuel Elias"
copyright = "2026, Emanuel Elias"
release = version = "5.1.0"
extensions = ["myst_parser", "sphinx_design", "sphinx.ext.autodoc", "sphinx.ext.viewcode"]
myst_enable_extensions = ["colon_fence", "attrs_block"]
myst_heading_anchors = 3
language = "en"  # build.py troca por pt_BR na segunda montagem
locale_dirs = [str(Path(__file__).parent / "locale")]
templates_path = ["_templates"]
html_theme = "furo"
html_title = "FitRecipe"
html_static_path = ["_static", "../src/fitrecipe/ui/icon.svg", "../src/fitrecipe/ui/sans.woff2", "../src/fitrecipe/ui/sans-ext.woff2"]
html_css_files = ["fitrecipe.css"]
html_favicon = "../src/fitrecipe/ui/icon.svg"
html_copy_source = False
html_sidebars = {"**": ["sidebar/scroll-start.html", "sidebar/search.html", "sidebar/navigation.html", "sidebar/scroll-end.html"]}
html_theme_options = {
    "announcement": "on",  # a barra do topo está em _templates/page.html
    "top_of_page_buttons": [],
    "light_css_variables": {
        "font-stack": "'Rethink Sans', system-ui, sans-serif", "font-stack--headings": "'Rethink Sans', system-ui, sans-serif",
        "color-brand-primary": "#33132f", "color-brand-content": "#b3261e", "color-brand-visited": "#8a2f6b",
        "color-foreground-primary": "#33132f", "color-foreground-secondary": "#5d4259", "color-foreground-muted": "#6b5167",
        "color-background-secondary": "#fffaf0", "color-background-border": "#eee1ea", "color-sidebar-background": "#fffaf0", "color-sidebar-background-border": "#f1e4c4",
        "color-sidebar-item-background--hover": "#ffeebc", "color-sidebar-item-background--current": "#ffe08a", "color-sidebar-link-text--top-level": "#33132f", "color-inline-code-background": "#f8f1e2",
    },
    "dark_css_variables": {
        "color-brand-primary": "#ffc629", "color-brand-content": "#ffb3a3", "color-brand-visited": "#e5a8cf",
        "color-background-primary": "#1d0d1b", "color-background-secondary": "#271424", "color-background-border": "#4a2e46", "color-foreground-primary": "#f8eff6",
        "color-foreground-secondary": "#d3bccf", "color-foreground-muted": "#bfa5ba", "color-sidebar-background": "#271424", "color-sidebar-background-border": "#4a2e46",
        "color-sidebar-item-background--hover": "#3f2239", "color-sidebar-item-background--current": "#55304d", "color-sidebar-link-text--top-level": "#f8eff6", "color-inline-code-background": "#341c30",
    },
}
autodoc_member_order = "bysource"
autodoc_mock_imports = ["anthropic"]


def other_language(app, pagename, templatename, context, doctree):
    """Diz ao botão de idioma qual é a mesma página na outra língua."""
    english = app.config.language == "en"
    pages = PAGES if english else {pt: en for en, pt in PAGES.items()}
    up = "../" * pagename.count("/")
    context["english"] = english
    context["other_page"] = f"{up}{'pt/' if english else '../'}{pages.get(pagename, pagename)}.html"


def setup(app):
    app.connect("html-page-context", other_language)
