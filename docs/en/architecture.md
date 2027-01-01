# Architecture

The project starts from LupaRAG, with the agents rearranged so the first word arrives as early as possible.

```text
question ─► rules ─► search ─► cards on screen ─► writer ─► code checks ─► sentence on screen
            <1 ms     ~1 ms                         │       (every sentence)
               │                                    └─► verifier, only on risky subjects
               └─► planner, only if they found fewer than 3 recipes
```

## What changed from LupaRAG

| In LupaRAG | Here | Why |
|---|---|---|
| Planner on every question | Rules first, a model only when they are not enough | One call less on the common path |
| Whole answer at once | Streamed sentence by sentence | Reading starts before the text ends |
| Verifier on every answer | Code on every sentence, a model only for health and safety | Code checks numbers in under 1 ms |
| A rejected draft becomes "I don't know" | The answer is rebuilt from the collection's data | People always get a recommendation |

## The agents

| Role | File | What it does |
|---|---|---|
| Rules | `query.py` | Reads limits, diets, cuisines, proteins and exclusions, in Portuguese and English |
| Planner | `pipeline.py` | Turns what the rules missed into filters |
| Retriever | `index.py` | Filters and ranks the recipes |
| Writer | `pipeline.py` | Recommends, or answers about the recipe |
| Guard | `guard.py` | Checks each sentence before it is shown |
| Verifier | `pipeline.py` | A second opinion when there is risk, such as allergy, pregnancy or undercooked meat |

## The checks

Each sentence has to pass these rules to appear:

- In search, every number exists in the recipes the model was given.
- In the chat, every calorie or nutrient number exists in the recipe, or the sentence calls it an estimate.
- No sentence promises that a dish is safe for someone with an allergy.

A recommendation that cites none of the given recipes is discarded and rebuilt from the data.

On risky subjects nothing appears until the verifier approves. If it refuses or fails, the person sees a note to talk to a professional.

## Search

The collection is one SQLite file. On opening, calories, macros and labels go into arrays in memory, and each label becomes a bit mask. A filter is an operation on those arrays. Words use the FTS5 index, and the most requested lists stay in a cache. When few words match, search by meaning completes the result, if it is on.

If nothing meets every filter, search drops the words, says so on screen and keeps the numeric limits.

## Why not Rust

Measured with the full collection, on a 4-core server and a single process:

| Measure | Time |
|---|---|
| Search inside the program, warm | 0.4 to 1.5 ms |
| Search over the network, one person at a time | median 4 ms, p95 14 ms |
| 16 people at once | 620 searches per second, median 22 ms |
| Opening the collection | 0.4 s |

The heavy parts already run in C, inside SQLite and NumPy. What people feel is the AI model's time, and changing the server's language would not change that. `--workers` uses the other cores.

## Other care with speed

- Repeated questions come back from a cache for 7 days.
- The recipe comes first in the request to the model, to use the provider's prefix cache.
- The model gets only 4 recipes and only the fields it needs.
- Pages use ETag, photos are WebP and fonts come from the site itself.

## Security

- Recipe text goes to the model as data, with an order to ignore instructions inside it.
- The page has a strict content policy and loads nothing from other domains.
- There is a limit of AI questions per address. The address is stored as a scrambled code, not as text.
