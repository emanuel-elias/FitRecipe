# The solution

FitRecipe helps people who train or watch what they eat answer a simple question: **what can I eat today that fits my diet?** You write the way you speak, and the site shows recipes from all over the world with servings, calories and macros, per serving and in total.

![Architecture: devices, server, data and AI models](../_static/architecture.svg)

## The problem and the answer

| Problem | How the project solves it |
|---|---|
| Many recipe sites do not show nutrition | No recipe gets in without servings, calories, protein, carbs and fat |
| Common filters do not understand a sentence | Rules in Portuguese and English read limits, diets, cuisines and exclusions |
| An AI can make numbers up | Code compares each number with the recipe before showing the sentence |
| AI answers take time | The recipes appear first, and the AI writes as it goes |
| Paid models are expensive | The same site works without AI, with free models or with the cloud |

## How the AI works

The central idea is to **use the model only where it makes a difference**. Search, filters, ranking and number checks are ordinary code. This is RAG (retrieval-augmented generation): the model writes only from the recipes that search found.

A question such as "chicken dinner, high in iron, under 500 kcal" goes through these steps:

1. **Rules** turn the sentence into filters: chicken, high in iron, up to 500 kcal.
2. **Search** filters the 166,440 recipes and puts first those with more protein, less fat and a lower glycemic load. The cards are already on screen.
3. The **writer**, a language model, gets the best 4 and explains the choice.
4. The **guard**, which is code, checks each sentence. A number that is not in the recipe drops the sentence.
5. The **verifier**, a second model, steps in only on health or food safety. If it refuses, the person sees a note to seek a professional.

The **planner**, another model, is called only when the rules find fewer than 3 recipes.

| Profile | Models | Cost |
|---|---|---|
| `offline` | None. Simple rules answer | Free |
| `ollama` | Qwen 3.5 writes, Llama 3.2 checks, on your machine | Free |
| `huggingface` | Hosted open models | Small free quota |
| `cloud` | Claude, with optional GPT and Gemini | Pay per use |

Each role has a list of models: if the first one fails, the next one answers. You change them in `models.yaml`, without touching code. See [AI models](models.md) and [Architecture](architecture.md).

## Where it runs

It is a website that also installs as an app (PWA). One codebase serves every device.

| Device | Screen layout | How to install |
|---|---|---|
| Android phone | Tabs at the bottom | **Install app**, in the browser menu |
| iPhone | Tabs at the bottom | **Share**, then **Add to Home Screen** |
| Android tablet and iPad | Icon rail on the side | Same as each system |
| Windows, macOS and Linux | Sidebar with names | Install icon in the address bar, in Chrome or Edge |

Saved recipes and the ones you already opened work without internet. Installing needs an HTTPS address.

:::{note}
The screens were tested in Chromium, at widths from 320 to 1,280 pixels. Physical devices, Safari and Firefox still need testing. The project is not on the Play Store yet: the steps are in [App](app.md).
:::

## Accessibility

The interface aims at WCAG 2.2 level AA: it works from the keyboard, talks to screen readers and has a page to change size, contrast and animations. Details, and what is still untested, are in [Accessibility](accessibility.md).

## What it is built with

| Resource | What it does here |
|---|---|
| Python and FastAPI | Server and API |
| SQLite with FTS5, and NumPy | Collection and search, with a 4 ms median |
| Ollama, Claude, GPT, Gemini and Hugging Face | Language models, your choice |
| Plain JavaScript and a service worker | Page, app and offline use |
| OAuth 2.0, OpenID Connect and scrypt | Accounts with Google, Facebook, LinkedIn, Apple and email |
| Docker and Docker Compose | Site and models start with one command |
| Kubernetes, with Kustomize | The site in a cluster, with health checks, HTTPS and a volume for accounts |
| GitHub Actions | Tests on every push, and publishing of these docs |
| pytest, Ruff and Sphinx | Tests, code style and documentation |

## For the best experience

| Part | Recommended |
|---|---|
| Browser | A current version of Chrome, Edge, Safari or Firefox |
| Installing | Install it as an app, to open full screen and offline |
| AI on a public site | `cloud` profile. No graphics card needed |
| AI at home | `ollama` profile. With an 8 GB graphics card, use `ollama-8gb` |
| Server | About 1 GB of memory for the site, not counting the models |
| A single server | Docker. It is the simplest way |
| You already have a cluster | Kubernetes, with the files in `k8s/` |

## Step by step

**To get it running**, follow [Getting started](start.md) on your machine or [Publishing](deploy.md) on a server. The shortest way is:

```bash
docker compose up demo      # open http://127.0.0.1:8000
```

**To use it:**

1. **Search.** Write what you want to eat, such as "chicken with more than 30 g of protein dairy free".
2. **Filter.** Pick the protein, the country, the nutrient under **High in** and the limits for calories and macros.
3. **Open the recipe.** See servings, nutrition and ingredients. Change how many servings you will eat and the **You** column does the math.
4. **Ask.** Request an ingredient swap or a cooking tip in the chat beside it.
5. **Save.** Tap the heart. With an account, the recipe shows up on all your devices.
6. **Go to the source.** At the end of the page is the link to the site the recipe came from.
7. **Adjust the screen.** Under **Accessibility**, in the footer, change size, contrast and animations.

The full guide is in [Using the site](using.md).

## Known limits

- Nutrition is approximate. Vitamins, minerals and glycemic index are estimated from the ingredients.
- Diet labels are not a guarantee for people with allergies.
- Most of the 166,440 recipes show the data and send you to the original site for the method.
- Accounts live in an SQLite file, so the site runs on one server at a time.
