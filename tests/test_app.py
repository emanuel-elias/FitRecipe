import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from fitrecipe import api, classify, cuisines, guard, index, labels, nutrients, nutrition, pipeline
from fitrecipe.config import Config, Profile
from fitrecipe.query import understand
from fitrecipe.router import ModelError, Router, strip_thinking

SEED = json.loads((Path(__file__).parents[1] / "data/reference/seed.json").read_text(encoding="utf-8"))[:12]


def both(r, **k):
    """Receita de teste nos dois idiomas."""
    return {"title_en": r["title"], "title_pt": r["title"], "ingredients_en": r["ingredients"], "ingredients_pt": r["ingredients"], "steps_en": r.get("steps", []),
            "steps_pt": r.get("steps", []), "servings": r.get("servings"), "minutes": r.get("minutes"), "category": r.get("category"), "source": "t", "license": "t", **k}


@pytest.fixture
def db(tmp_path):
    d = index.create(tmp_path / "r.db")
    rows = [index.prepare(both(r, slug=f"s{i}", lang="pt", cuisines=["br"])) for i, r in enumerate(SEED)]
    assert all(rows) and index.write(d, rows) == len(SEED)
    return index.Store(tmp_path / "r.db")


@pytest.mark.parametrize("text,food,grams", [
    ("1 (15 oz) can black beans, drained", "black beans", 425), ("1 1/2 cups all-purpose flour", "flour", 187.5),
    ("½ cup olive oil", "olive oil", 108), ("2 large eggs", "egg", 100), ("1 stick butter", "butter", 113),
    ("3 dentes de alho", "garlic", 9), ("2 colheres de sopa de azeite", "olive oil", 27), ("1 lb boneless skinless chicken breasts", "chicken breast", 453.6),
    ("sal a gosto", "salt", 0), ("1 cup vegan cheese", None, None)])
def test_parse(text, food, grams):
    f, g = nutrition.parse(text)
    assert (f and f["name"]) == food
    assert g == (None if grams is None else pytest.approx(grams, rel=.01))


def test_no_servings_or_nutrition_is_left_out():
    base = both({"title": "x", "ingredients": ["2 eggs", "1 cup milk"]}, slug="x")
    assert index.prepare(base) is None
    assert index.prepare({**base, "servings": 2, "ingredients_en": ["2 eggs", "mystery", "mystery too"]}) is None
    assert index.prepare({**base, "servings": 2})


def test_diet_labels_need_every_ingredient():
    known, unknown = ["200 g tofu", "1 onion"], ["200 g tofu", "1 cup zorblax"]
    assert "vegana" in classify.tags(known, nutrition.analyse(known, 1))
    assert not {"vegana", "sem-gluten", "sem-lactose", "sem-porco-alcool"} & set(classify.tags(unknown, nutrition.analyse(unknown, 1)))


def test_title_or_method_can_veto_a_diet_label():
    def tags(title="Tofu", **k):
        return index.prepare(both({"title": title, "ingredients": ["1 lb tofu", "1 onion"], "servings": 2}, slug="a", **k))["tags"].split()
    assert {"vegana", "sem-porco-alcool"} <= set(tags("Tofu Tacos"))
    assert "vegana" not in tags("Fish Tacos")
    assert "sem-porco-alcool" not in tags(method="add a splash of wine")
    assert not {"sem-gluten", "vegana"} & set(tags(also="dg"))
    assert "vegana" not in tags(whole=False)


@pytest.mark.parametrize("q,want", [
    ("frango com mais de 30g de proteína", {"limits": [("protein", ">=", 30)]}), ("até 300 kcal sem glúten", {"limits": [("kcal", "<=", 300)], "tags": ["sem-gluten"]}),
    ("snack proteico", {"tags": ["snack-proteico"]}), ("rica em vitamina D", {"tags": ["rica-em-vitamina-d"]}), ("menos de 10 g de gordura", {"limits": [("fat", "<=", 10)]}),
    ("high protein under 400 calories", {"limits": [("kcal", "<=", 400)], "tags": ["alta-proteina"]}), ("gluten free and dairy free", {"tags": ["sem-gluten", "sem-lactose"]}),
    ("comida norueguesa", {"cuisines": ["c-no"]}), ("pratos da China", {"cuisines": ["c-cn"]}), ("Nordic dishes", {"cuisines": ["g-nordic"]}),
    ("peixe", {"proteins": ["p-peixe"]}), ("pratos muçulmanos", {"cuisines": ["g-muslim"]}), ("greek yogurt", {"cuisines": []}), ("batata inglesa", {"cuisines": []}),
    ("charcutaria com pouca gordura", {"tags": ["pouca-gordura"]}), ("low-fat curry", {"tags": ["pouca-gordura"]}), ("pão sírio", {"terms": [["pita"]], "cuisines": []})])
def test_understand(q, want):
    u = understand(q)
    assert {k: u[k] for k in want} == want


def test_cuisine_of_a_dish():
    assert cuisines.find("Swedish Meatballs") == ["se"] and cuisines.find("Lasagna") == ["it"] and cuisines.find("x", ["Norwegian"]) == ["no"]
    assert cuisines.find("Beef Sfiha") == ["lb"] and cuisines.find("Churrasco") == ["br"]
    assert cuisines.find("Greek Yogurt Bowl") == [] and cuisines.find("English Muffin Pizza") == []
    assert {"no", "se", "dk", "fi", "is"} == set(cuisines.region_codes("nordic"))


def test_every_label_has_both_languages():
    for group in (labels.TAGS, labels.PROTEINS, labels.CATEGORIES, cuisines.REGIONS):
        assert all(len(v) == 2 and all(v) for v in group.values())
    assert all(c["pt"] and c["en"] for c in cuisines.CUISINES.values())
    assert set(nutrients.BY_TAG) <= set(labels.TAGS)


def test_search_filters(db):
    r = db.search("", proteins=["p-frango", "p-peixe"], ranges={"kcal_max": 500, "protein_min": 20})
    assert r["total"] == 3 and all(x["kcal"] <= 500 and x["protein"] >= 20 for x in r["results"])
    assert all("queijo" not in x["title"] for x in db.search("ovos sem queijo")["results"])
    assert db.search("chicken")["total"] == db.search("frango")["total"] == 2
    assert db.search("comida brasileira")["total"] == len(SEED) and db.search("comida japonesa")["total"] == 0
    assert db.search("", cuisines=["c-br"])["total"] == len(SEED) and db.search("", cuisines=["c-jp"])["total"] == 0  # filtro por país
    db.search("\"' OR * NEAR( ) -- sem")  # sintaxe do FTS não vaza


def test_pages_and_sorting_cover_everything_once(db):
    pages = [x["id"] for p in range(1, 5) for x in db.search("", page=p, size=4)["results"]]
    assert sorted(pages) == list(range(1, len(SEED) + 1))
    kcal = [x["kcal"] for x in db.search("", sort="calorias")["results"]]
    assert kcal == sorted(kcal)


def test_recipe_comes_in_the_language_asked(tmp_path):
    d = index.create(tmp_path / "x.db")
    index.write(d, [index.prepare({**both({"title": "Chicken soup", "ingredients": ["chicken", "onion"], "servings": 2}, slug="a"), "title_pt": "Canja", "ingredients_pt": None,
                                   "nutrition": dict(kcal=300, protein=30, carbs=20, fat=10, fiber=1, sugar=1, satfat=1, sodium=1), "partial": True})],
                {"chicken": "frango", "onion": "cebola"})
    s = index.Store(tmp_path / "x.db")
    assert (s.get("a", "pt")["title"], s.get("a", "pt")["ingredients"]) == ("Canja", ["frango", "cebola"])
    assert (s.get("a", "en")["title"], s.get("a", "en")["ingredients"]) == ("Chicken soup", ["chicken", "onion"])


class Fake:
    """Modelo de mentira: escreve os pedaços dados e responde em JSON o que foi combinado."""

    def __init__(self, text="", planner=None, verifier=None):
        self.text, self.json, self.asked, self.profile = text, {"planner": planner, "verifier": verifier}, [], Profile("fake", "", {})

    def ask(self, role, system, payload, required, trace, tokens=0):
        self.asked.append(role)
        if isinstance(self.json[role], Exception):
            raise self.json[role]
        return self.json[role]

    def stream(self, role, system, payload, trace, on_text):
        self.asked.append(role)
        if isinstance(self.text, Exception):
            raise self.text
        for i in range(0, len(self.text), 7):
            on_text(self.text[i:i + 7])


def run(job):
    """(resultado, texto que a pessoa viu chegar)"""
    seen = []
    r = job(seen.append)
    return r, "".join(e.get("text", "") for e in seen), [next(iter(e)) for e in seen]


def test_common_question_uses_one_model_and_shows_recipes_first(db):
    f = Fake("Crepioca [1] tem 24 g de proteína. Boa opção.")
    r, seen, order = run(lambda put: pipeline.Pipeline(f, db).ask("frango até 900 kcal", "pt", put)) if db.search("frango até 900 kcal")["total"] >= 3 else \
        run(lambda put: pipeline.Pipeline(f, db).ask("ovos", "pt", put))
    assert order[0] in ("found", "step") and order.index("found") < order.index("text")
    assert f.asked.count("writer") == 1 and "verifier" not in f.asked


def test_invented_number_never_reaches_the_reader(db):
    f = Fake("Tem 9.999 g de proteína por porção [1]. Ótima escolha [1].")
    r, seen, _ = run(lambda put: pipeline.Pipeline(f, db).ask("receita", "pt", put))
    assert "9.999" not in seen + r.answer and "Ótima escolha" in r.answer and r.citations == [1]


def test_answer_is_rebuilt_from_data_when_nothing_survives(db):
    f = Fake("Tem 9999 kcal [1].")
    r, _, order = run(lambda put: pipeline.Pipeline(f, db).ask("receita", "pt", put))
    assert "replace" in order and "9999" not in r.answer and r.citations == [1, 2, 3] and not r.abstained


def test_health_question_waits_for_the_second_model(db):
    recipe, q = db.get(1), "sou alérgico a leite, posso comer?"
    f = Fake("Não contém leite na lista.", verifier={"supported": True})
    r, seen, order = run(lambda put: pipeline.Pipeline(f, db).chat(recipe, [], q, "pt", put))
    assert f.asked == ["writer", "verifier"] and order.count("text") == 1 and not r.abstained
    for verdict in ({"supported": False}, ModelError("x")):
        r, seen, _ = run(lambda put, verdict=verdict: pipeline.Pipeline(Fake("Pode comer.", verifier=verdict), db).chat(recipe, [], q, "pt", put))
        assert r.abstained and seen == "" and "Pode comer" not in r.answer


@pytest.mark.parametrize("sentence,held", [
    ("Esse prato é seguro para alérgicos.", True), ("This is completely safe for people with allergies.", True), ("Use 300 g de proteína.", True), ("Com quinoa, fica com cerca de 31 g de proteína.", False),
    ("Asse a 180 °C por 25 minutos.", False), ("Troque o arroz por 150 g de quinoa.", False)])
def test_guard(sentence, held):
    assert bool(guard.problem(sentence, "pt", {20.0}, strict=False)) == held


def test_gate_releases_whole_sentences():
    out = []
    g = guard.Gate(lambda s: "ruim" in s and "x", out.append)
    for piece in ("Use 1.5 x", "ícara. Isto é ru", "im. Fi", "m"):
        g.feed(piece)
    assert g.close() == "Use 1.5 xícara. Fim" and out == ["Use 1.5 xícara. ", "Fim"] and len(g.held) == 1


def test_same_question_is_answered_from_memory(db, tmp_path):
    f = Fake("Pode congelar por 3 meses.")
    p = pipeline.Pipeline(f, db, answers=pipeline.Answers(tmp_path / "c"))
    first, again = (p.chat(db.get(1), [], q, "pt") for q in ("Dá para congelar?", "dá para CONGELAR?"))
    assert again.cached and again.answer == first.answer and f.asked == ["writer"]


def test_thinking_is_hidden():
    assert "".join(strip_thinking(iter(["<thi", "nk>segredo</th", "ink>\n\nOi", " você"]))) == "Oi você"
    assert "".join(strip_thinking(iter(["Oi", " você"]))) == "Oi você"


def test_router_streams_and_falls_back():
    import httpx

    def server(request):
        body = json.loads(request.content)
        if body["model"] == "a":
            return httpx.Response(500)
        lines = [{"choices": [{"delta": {"content": x}}]} for x in ("Olá, ", "mundo")] + [{"choices": [], "usage": {"prompt_tokens": 10, "completion_tokens": 2}}]
        return httpx.Response(200, text="".join(f"data: {json.dumps(x)}\n\n" for x in lines) + "data: [DONE]\n\n")
    config = Config({"x": {"base_url": "http://x"}}, {}, {"x": [1, 1]})
    r = Router(config, Profile("p", "", {"writer": ["x:a", "x:b"]}), httpx.Client(transport=httpx.MockTransport(server)))
    trace, out = [], []
    r.stream("writer", "s", {}, trace, out.append)
    assert "".join(out) == "Olá, mundo" and [c.ok for c in trace] == [False, True] and trace[1].output_tokens == 2 and trace[1].cost_usd == pytest.approx(12e-6)


@pytest.fixture
def client(db, monkeypatch, tmp_path):
    monkeypatch.setattr(api, "store", lambda: db)
    monkeypatch.setattr(api, "CACHE", tmp_path)
    monkeypatch.setattr(api, "PER_HOUR", 2)
    monkeypatch.setattr(api, "pipeline", lambda: pipeline.Pipeline(Fake("Boa [1]."), db))
    return TestClient(api.app)


def test_api(client):
    r = client.get("/api/recipes/s1")
    assert r.json()["servings"] and r.json()["kcal"] and r.json()["similar"]
    assert client.get("/api/recipes/s1", headers={"If-None-Match": r.headers["etag"]}).status_code == 304
    assert client.get("/api/recipes/nada?lang=en").json()["detail"] == "Recipe not found."
    assert client.get("/api/stats?lang=en").json()["proteins"][0]["label"] == "Chicken"
    events = [json.loads(x[6:]) for x in client.post("/api/ask", json={"question": "receita"}).text.split("\n\n") if x]
    assert events[-1]["result"]["answer"] == "Boa [1]." and any("found" in e for e in events)
    assert client.post("/api/recipes/s1/chat", json={"question": "congela?", "lang": "en"}).status_code == 200
    assert client.post("/api/ask", json={"question": "receita"}).status_code == 429


def test_pages_carry_data_for_search_engines(client):
    pt, en = client.get("/receita/s1").text, client.get("/en/recipe/s1").text
    assert 'lang="pt-BR"' in pt and 'lang="en"' in en and 'hreflang="en"' in pt and '"@type": "Recipe"' in pt
    assert client.get("/receita/nada").status_code == 404 and client.get("/en/search").status_code == 200
    assert "<loc>" in client.get("/sitemap.xml").text
    assert "default-src 'self'" in client.get("/").headers["content-security-policy"]


def test_packed_database_opens(db, tmp_path):
    import lzma
    (tmp_path / "p.db.xz").write_bytes(lzma.compress((tmp_path / "r.db").read_bytes(), preset=0))
    assert index.Store(tmp_path / "p.db").n == len(SEED)


def test_protein_named_in_the_title_counts_even_if_the_list_omits_it():
    from fitrecipe.classify import title_proteins
    assert title_proteins("Crock-Pot Turkey and Ham Soup") == ["p-peru", "p-suina"]
    assert title_proteins("Rice With Chicken Broth") == title_proteins("Vegan Chicken Salad") == []


@pytest.mark.parametrize("q,tags", [
    ("rica em ferro", ["rica-em-ferro"]), ("foods high in magnesium and zinc", ["rica-em-magnesio", "rica-em-zinco"]), ("vitamina de banana", []), ("frango na panela de ferro", []),
    ("baixo índice glicêmico", ["baixo-indice-glicemico"])])
def test_nutrients_in_the_search_text(q, tags):
    assert understand(q)["tags"] == tags


def test_glycemic_load_and_priority():
    lentils, rice = (nutrition.analyse((x, "1 tablespoon olive oil"), 2) for x in ("200 g lentils", "200 g rice"))
    assert lentils["gi"] < 55 < rice["gi"]
    base = {"kcal": 400, "protein": 40, "carbs": 30, "fat": 8, "fiber": 5}
    best = classify.priority(base, 40)
    assert best > classify.priority({**base, "protein": 15}, 40) and best > classify.priority({**base, "fat": 25}, 40) and best > classify.priority({**base, "carbs": 70}, 80)


def test_dry_spices_do_not_inflate_minerals():
    assert nutrition.analyse(("400 g chicken breast", "200 g paprika"), 2)["per_serving"]["iron"] < 3


def test_dish_named_in_the_search_comes_first(db):
    title = db.search("")["results"][-1]["title"]
    assert db.search(title)["results"][0]["title"] == title


def test_installable_app(client):
    for lang, home in (("pt", "/"), ("en", "/en")):
        assert f'href="/manifest.{lang}.webmanifest"' in client.get(home).text
        m = client.get(f"/manifest.{lang}.webmanifest")
        assert "json" in m.headers["content-type"] and m.json()["start_url"] == home
        assert all(client.get(i["src"]).status_code == 200 for i in m.json()["icons"]) and {i.get("purpose") for i in m.json()["icons"]} == {None, "maskable"}
    assert client.get("/sw.js").headers["cache-control"] == "no-cache"
    assert all(client.get(p).status_code == 200 for p in ("/salvas", "/en/saved", "/paises", "/en/countries", "/ia", "/en/ai", "/acessibilidade", "/en/accessibility"))
    saved = client.get("/api/cards?slug=s3&slug=nada&slug=s1").json()["results"]
    assert [x["slug"] for x in saved] == ["s3", "s1"] and client.get("/api/cards").json()["results"] == []


def test_every_recipe_page_has_vitamins_with_daily_share(client):
    r = client.get("/api/recipes/s1").json()
    assert len(r["micro"]) == 22 and all(x["unit"] and x["rich"] == (x["share"] >= .3) for x in r["micro"])


def test_compound_terms_are_found_as_one(tmp_path):
    """O índice não guarda posições: "arroz integral" não pode achar arroz branco com farinha integral."""
    d = index.create(tmp_path / "c.db")
    lists = {"a": ["200 g brown rice", "300 g chicken breast"], "b": ["200 g white rice", "300 g chicken breast", "1 tbsp brown sugar"]}
    index.write(d, [index.prepare(both({"title": f"Bowl {k}", "ingredients": v, "servings": 2}, slug=k)) for k, v in lists.items()])
    assert [r["slug"] for r in index.Store(tmp_path / "c.db").search("arroz integral")["results"]] == ["a"]


def test_requirements_match_pyproject():
    import tomllib
    root = Path(__file__).parents[1]
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    lines = (root / "requirements.txt").read_text(encoding="utf-8").splitlines()
    assert sorted(x for x in lines if x and not x.startswith("#")) == sorted(project["dependencies"] + project["optional-dependencies"]["cloud"])
