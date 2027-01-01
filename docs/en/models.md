# AI models

`models.yaml` says which model does each job. Change it there, without touching the code.

| Role | When it is called |
|---|---|
| `writer` | On every question. It decides the speed |
| `planner` | Only when the rule-based search finds fewer than 3 recipes |
| `verifier` | Only when the subject is health or food safety |
| `embeddings` | Optional. Completes the search when few words match |

Each role has a list. The first model that works answers, and the next ones are a reserve.

| Profile | Who it is for |
|---|---|
| `offline` | Opening the site and running the tests without a model |
| `ollama` | Free, local use |
| `ollama-8gb` | An 8 GB graphics card |
| `huggingface` | Hosted open models |
| `hybrid` | Local, with a hosted reserve |
| `cloud` | Paid APIs. The best fit for a public site |

## Search by meaning

```bash
ollama pull qwen3-embedding:0.6b
fitrecipe embed
```

The command creates one vector per recipe. It takes a while, can be interrupted and picks up where it stopped.

## Measuring

```bash
fitrecipe eval --profile ollama     # accuracy and time to the first sentence
fitrecipe ask "light dinner with fish" --lang en --profile ollama
python scripts/bench.py             # search speed, with the site running
```
