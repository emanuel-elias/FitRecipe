<div align="center">

<img src="src/fitrecipe/ui/icon.svg" width="112" alt="">

# FitRecipe

**Fitness recipes from all over the world, with calories and macros on every one. Search, filter and chat with the recipe on a phone, tablet or computer.**

[![Leia em português](https://img.shields.io/badge/Portugu%C3%AAs-ffc629?style=for-the-badge)](README.pt-BR.md) [![Documentation](https://img.shields.io/badge/Documentation-33132f?style=for-the-badge)](https://emanuel-elias.github.io/FitRecipe/docs-fitrecipe/)

![CI](https://github.com/emanuel-elias/FitRecipe/actions/workflows/ci.yml/badge.svg) ![Multi-agent generative AI](https://img.shields.io/badge/multi--agent-generative%20AI-b3261e) ![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-33132f) ![All rights reserved](https://img.shields.io/badge/license-all%20rights%20reserved-ffc629)

![FitRecipe home page, with dishes from many countries](docs/_static/home.webp)

<img src="docs/_static/phone.webp" width="24%" alt="Home page on a phone"> <img src="docs/_static/recipe-phone.webp" width="24%" alt="Recipe on a phone"> <img src="docs/_static/tablet-en.webp" width="39%" alt="Nutrient filter on a tablet">

</div>

## What it does

- **Searches in English and Portuguese.** It understands sentences such as "chicken with more than 30 g of protein dairy free".
- **Full nutrition.** Every recipe shows servings, calories, protein, carbs and fat, per serving and in total.
- **Filter by nutrient.** Recipes high in iron, magnesium, vitamin C or any other of 13 vitamins, 9 minerals and fiber.
- **Ordered for a diet.** More protein, less fat and a lower glycemic load come first.
- **Other filters.** Protein type, calories, macros, protein snacks, diets and country.
- **166,440 recipes from 101 countries.** Each one ends with a link to the page it came from.
- **Chat with the recipe.** Swaps, technique, portions and storage, with the answer appearing sentence by sentence.
- **Accounts.** Sign up by email or with Google, Facebook, LinkedIn and Apple. Saved recipes follow the person, and there is a screen to manage users.
- **An app.** It installs on Android, iPhone and computers. Saved recipes open without internet.
- **Fast.** Search answers in about 4 ms. The cards appear before the AI starts writing.

## How to use it

1. **Search** in your own words: "chicken with more than 30 g of protein dairy free".
2. **Filter** by protein, country, nutrient, calories and macros.
3. **Open the recipe** and say how many servings you will eat. The site does the math.
4. **Ask the AI** about swaps, technique or storage.
5. **Save** with the heart. With an account, it shows up on all your devices.
6. **Install it as an app** from the browser menu. On iPhone, use **Share** and **Add to Home Screen**.

[The solution](docs/en/solution.md) explains the whole project: AI, architecture, devices, resources and recommendations.

## Where it runs

| Device | Screen |
|---|---|
| Android phone and iPhone | Tabs at the bottom |
| Android tablet and iPad | Icon rail on the side |
| Windows, macOS and Linux | Sidebar |

The screens were tested in Chromium, from 320 to 1,280 pixels. Physical devices, Safari and Firefox still need testing.

## Accessibility

The site works from the keyboard, talks to screen readers and has a page to change size, contrast and animations. The automated axe-core test found no WCAG 2.2 AA violations in 54 screen combinations. Testing with real screen readers is still to be done. See [Accessibility](docs/en/accessibility.md).

<img src="docs/_static/accessibility.webp" width="60%" alt="Accessibility page, with size, contrast and animations">

## Run it

These steps are for the author and for people with written permission. See [License](#license).

```bash
git clone https://github.com/emanuel-elias/FitRecipe && cd FitRecipe
bash setup.sh --start                                         # Linux and macOS
powershell -ExecutionPolicy Bypass -File setup.ps1 -Start     # Windows
```

The installer creates the environment, installs [requirements.txt](requirements.txt), prepares `.env`, opens the collection and starts the site at <http://127.0.0.1:8000>.

That runs search without any model. To turn the AI on:

| Option | How |
|---|---|
| Local and free, with [Ollama](https://ollama.com) | `bash setup.sh --ollama --start` or, on Windows, `setup.ps1 -Ollama -Start` |
| Cloud | `bash setup.sh --cloud`, or `setup.ps1 -Cloud`, and the key in `.env` |
| Docker | `docker compose up demo` (no AI) or `docker compose up app` (with Ollama) |
| Kubernetes | `kubectl apply -k k8s/base`, after pushing the image and setting the domain. See [Publishing](docs/en/deploy.md#with-kubernetes) |

Email sign-up already works this way. To turn on Google, Facebook, LinkedIn and Apple, follow [Accounts](docs/en/accounts.md).

<img src="docs/_static/sign-in.webp" width="60%" alt="Sign-in screen with Google, Facebook, LinkedIn, Apple and email">

## Architecture

![Architecture: devices, server, data and AI models](docs/_static/architecture.svg)

## How it answers so fast

```mermaid
flowchart LR
  Q[Question] --> R[Rules<br>under 1 ms] --> S[Search<br>about 1 ms] --> C[Cards on screen]
  S --> W[Writer] --> G[Checked by code] --> F[Sentence on screen]
  R -. few matches .-> P[Planner] -.-> S
  G -. health and safety .-> V[Verifier] -.-> F
```

On the common path a single model is called. Code checks the numbers in each sentence before it appears, and a second model steps in only on risky subjects. The design starts from LupaRAG. See [Architecture](docs/en/architecture.md).

## Where the recipes come from

| Source | Recipes | What the site shows |
|---|---|---|
| [Food.com](https://www.kaggle.com/datasets/irkaal/foodcom-recipes-and-reviews) | 128,614 | Nutrition, ingredients without amounts and a link to the original |
| [Allrecipes](https://huggingface.co/datasets/Shengtao/recipe) | 11,742 | The same |
| BBC Good Food, Epicurious, BBC Food and 15 more sites, through [Open Recipes](https://huggingface.co/datasets/napsternxg/openrecipes-20170107-061401-recipeitems) (CC BY 3.0) | 3,668 | The same, with estimated nutrition |
| [Archana's Kitchen](https://www.kaggle.com/datasets/sukhmandeepsinghbrar/indian-food-dataset) | 1,550 | The same, with estimated nutrition |
| [Wikibooks](https://en.wikibooks.org/wiki/Cookbook:Table_of_Contents) in 8 languages | 1,002 | Full recipe, CC BY-SA 4.0 |
| [Povarenok.ru](https://huggingface.co/datasets/d0rj/povarenok_recipes_detail), from Russia | 16,416 | The same, translated |
| RecetasGratis and 5 more sites in Spanish, through [RecetasDeLaAbuela](https://huggingface.co/datasets/somosnlp/RecetasDeLaAbuela) | 3,319 | The same, translated and with estimated nutrition |
| FitRecipe | 129 | Full recipe |

The methods and photos of these sites belong to their authors, so they are not copied. The site's photos are from Open Images (Flickr, CC BY 2.0), with credit, and show a dish of the same kind, marked as illustrative. See [Collection](docs/en/collection.md).

## Technology

| Part | What it uses |
|---|---|
| Server | Python, FastAPI, SQLite FTS5 and NumPy |
| AI | Ollama or APIs, with answers streamed and checked by code |
| Accounts | Separate SQLite, scrypt passwords, server-side OAuth 2.0 and OpenID Connect |
| Page | Plain JavaScript, no framework or build step, and a service worker |
| Data | Custom importers, USDA SR28, TACO and translation with open models |
| Infrastructure | Docker, Docker Compose, Kubernetes with Kustomize, and GitHub Actions |
| Quality | pytest, Ruff, axe-core, search evaluation and Sphinx |

The way to the Play Store is described in [App](docs/en/app.md). It has not been done yet.

## Develop

```bash
bash setup.sh --dev && source .venv/bin/activate   # on Windows: setup.ps1 -Dev
pytest -q
ruff check src scripts tests
fitrecipe eval --profile offline
python docs/build.py
```

```text
setup.sh         installer for Linux and macOS; setup.ps1 for Windows
requirements.txt what the site depends on
src/fitrecipe/   API, agents, search, accounts and page
scripts/         importing, translation, photos and building the collection
data/            compressed collection, photos and reference tables
k8s/             Kubernetes files
docs/            documentation in Portuguese and English (Sphinx)
evals/ tests/    quality evaluation and tests
```

Steps for the repository, GitHub Pages and the server are in [Publishing](docs/en/deploy.md).

## Notes

Nutrition is approximate, and vitamins, minerals and glycemic index are always estimated from the ingredients. "Gluten free", "dairy free", "vegan" and "no pork or alcohol" labels come from reading the ingredients: they are not a guarantee for people with allergies, nor halal certification. The site does not replace a dietitian or doctor.

## Author

**Emanuel Elias** · [Website](https://emanuelelias.eng.br/) · [LinkedIn](https://www.linkedin.com/in/emanuel-elias/)

## License

© 2026 Emanuel Elias. All rights reserved. The code is here for reading only, as a portfolio: nobody may use, copy, modify or distribute it without written permission. The full text is in [LICENSE](LICENSE).

Third-party material follows its own license: Wikibooks recipes under CC BY-SA 4.0, each photo under the license shown on its recipe page, and the Rethink Sans font under OFL.
