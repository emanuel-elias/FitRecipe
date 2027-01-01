"""Regras no lugar de cada agente. NÃO são um modelo de linguagem.

Servem para os testes, para a integração contínua e para abrir o site sem baixar nada.
"""
import re

from .nutrition import norm
from .query import understand


def run(role, payload):
    """Agentes que respondem em JSON."""
    return {"use_rules": True} if role == "planner" else {"supported": True, "reason": "no model: code checks only"}


def write(payload):
    """O agente que escreve."""
    en = payload["answer_language"] == "English"
    return _chat(payload, en) if "recipe" in payload else _recommend(payload, en)


def _n(v):
    return f"{v:.0f}"


def _macros(n, en):
    return (f"{_n(n['kcal'])} kcal, {_n(n['protein'])} g of protein, {_n(n['carbs'])} g of carbs and {_n(n['fat'])} g of fat" if en else
            f"{_n(n['kcal'])} kcal, {_n(n['protein'])} g de proteína, {_n(n['carbs'])} g de carboidrato e {_n(n['fat'])} g de gordura")


def _recommend(p, en):
    return "\n".join(f"{r['title']} [{r['id']}]: {_macros(r['per_serving'], en)} {'per serving' if en else 'por porção'}." for r in p["recipes"][:3])


def _chat(p, en):
    r, q = p["recipe"], norm(p["question"])
    if re.search(r"calori|kcal|macro|prote|carb|gordur|\bfat\b|nutri", q):
        return (f"Each serving has {_macros(r['per_serving'], en)}. The whole recipe has {_n(r['total']['kcal'])} kcal and serves {r['servings']:g}." if en else
                f"Cada porção tem {_macros(r['per_serving'], en)}. A receita toda tem {_n(r['total']['kcal'])} kcal e serve {r['servings']:g}.")
    if re.search(r"ingredient|preciso comprar|lista|shopping", q):
        return ("Ingredients:\n" if en else "Ingredientes:\n") + "\n".join(f"- {i}" for i in r["ingredients"])
    if re.search(r"prepar|como (?:se )?faz|passo|modo|how (?:do|to)|method|steps", q):
        return "\n".join(f"{i}. {s}" for i, s in enumerate(r["steps"], 1)) if r["steps"] else \
            (f"The method is on the original page: {r['url']}" if en else f"O modo de preparo está na página original: {r['url']}")
    if re.search(r"quantas (?:pessoas|porcoes)|rende|serve|how many", q):
        return f"It makes {r['servings']:g} servings." if en else f"Rende {r['servings']:g} porções."
    words = {w for g in understand(q)["terms"] for w in g}
    hit = [i for i in r["ingredients"] if any(re.search(rf"\b{re.escape(w)}", norm(i)) for w in words)]
    if hit:
        return ("In the recipe: " if en else "Na receita: ") + "; ".join(hit) + "."
    return ("This site is running without an AI model, so I only answer about nutrition, ingredients, method and servings." if en else
            "O site está sem modelo de IA, então só respondo sobre nutrição, ingredientes, preparo e porções.")
