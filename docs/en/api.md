# HTTP API

With the site running, `/api/docs` has an interactive version. Every route takes `lang=pt` or `lang=en`.

| Route | What it does |
|---|---|
| `GET /api/search` | Search and filters |
| `GET /api/recipes/{slug}` | One recipe, with nutrition, source, photo and similar ones |
| `GET /api/stats` | Totals and the ids of every filter |
| `POST /api/ask` | AI search, streamed |
| `POST /api/recipes/{slug}/chat` | Chat with a recipe, streamed |
| `GET /health`, `GET /ready` | Process and collection status |

## Search

```bash
curl "http://127.0.0.1:8000/api/search?q=salmon&cuisine=g-nordic&protein_min=25&kcal_max=500&lang=en"
```

Parameters: `q`, `tag`, `protein` and `cuisine` (repeatable), `kcal_max`, `protein_min`, `fat_max`, `carbs_max`, `minutes_max`, `sort` (`proteina`, `calorias`, `tempo`), `page`, `size`.

## Streamed answers

The two AI routes reply with *server-sent events*. Each `data:` line is a JSON object with one key:

| Key | Meaning |
|---|---|
| `step` | An agent started: `planner`, `writer` or `verifier` |
| `found` | The recipes, before any text |
| `text` | One more checked sentence. Append it |
| `replace` | Discard what was shown and show this |
| `result` | The end, with the full answer and timing |
| `error` | The AI did not answer |

```bash
curl -N -X POST http://127.0.0.1:8000/api/ask -H "Content-Type: application/json" \
  -d '{"question": "light dinner with fish", "lang": "en"}'
```

## Accounts

The session lives in a cookie. The `/api/admin` routes need the administrator role. Requests coming from another site are refused.

| Route | What it does |
|---|---|
| `GET /api/account` | Who is signed in and the ways to sign in |
| `POST /api/account` | Create an account: `name`, `email`, `password` |
| `PATCH /api/account` | Change the name |
| `POST /api/account/delete` | Delete the account: `password` |
| `POST /api/account/login`, `/logout` | Sign in and out |
| `PUT /api/account/email`, `/password` | Change email or password |
| `POST /api/account/email/confirm`, `/password/forgot`, `/password/reset` | Links sent by email |
| `GET /api/account/export` | Download the data |
| `GET, POST /api/account/saved`, `DELETE /api/account/saved/{slug}` | Saved recipes |
| `DELETE /api/account/links/{provider}` | Disconnect a service |
| `GET /auth/{provider}` | Start signing in with `google`, `facebook`, `linkedin` or `apple` |
| `GET, POST /api/admin/users` | List and add users |
| `PATCH, DELETE /api/admin/users/{id}` | Edit, suspend and delete |

Errors carry `detail`, with the message, and `code`, with a fixed name.
