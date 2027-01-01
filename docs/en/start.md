# Getting started

You need Python 3.11 or newer.

## With the installer

```bash
git clone https://github.com/emanuel-elias/FitRecipe && cd FitRecipe
bash setup.sh --start                                         # Linux and macOS
powershell -ExecutionPolicy Bypass -File setup.ps1 -Start     # Windows
```

| Linux and macOS | Windows | What it does |
|---|---|---|
| (nothing) | (nothing) | Installs everything and leaves search ready, without AI |
| `--ollama` | `-Ollama` | Downloads the free models and turns on local AI |
| `--cloud` | `-Cloud` | Picks cloud AI. Only the key in `.env` is missing |
| `--dev` | `-Dev` | Also installs tests and docs |
| `--start` | `-Start` | Starts the site at the end |

Run it again whenever you like: your `.env` and accounts stay. On Windows, the installer uses `winget` to install Python or Ollama if they are missing.

## By hand

```bash
git clone https://github.com/emanuel-elias/FitRecipe && cd FitRecipe
python -m venv .venv && source .venv/bin/activate   # on Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
cp .env.example .env
```

## Without AI

```bash
FIT_PROFILE=offline fitrecipe serve
```

Open <http://127.0.0.1:8000>. Search, filters and recipes work in full. The chat answers with simple rules. On first run the program unpacks the collection, which takes a few seconds.

## With AI on your machine

Install [Ollama](https://ollama.com) and download the models of the default profile:

```bash
ollama pull qwen3.5:2b
ollama pull qwen3.5:4b
ollama pull llama3.2:3b
fitrecipe serve
```

## With AI in the cloud

Put a key in `.env` and pick the `cloud` profile:

```bash
pip install -e ".[cloud]"
echo "FIT_PROFILE=cloud" >> .env
echo "ANTHROPIC_API_KEY=your-key" >> .env
fitrecipe serve
```

`fitrecipe models` shows which models are ready in each profile.

## With Docker

```bash
docker compose up demo   # no AI
docker compose up app    # with Ollama; downloads a few GB the first time
```
