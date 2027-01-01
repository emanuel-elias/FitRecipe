# API HTTP

Com o site no ar, `/api/docs` traz a versão interativa. Toda rota aceita `lang=pt` ou `lang=en`.

| Rota | O que faz |
|---|---|
| `GET /api/search` | Busca e filtros |
| `GET /api/recipes/{slug}` | Uma receita, com nutrição, fonte, foto e parecidas |
| `GET /api/stats` | Totais e os ids de todos os filtros |
| `POST /api/ask` | Busca com IA, transmitida ao vivo |
| `POST /api/recipes/{slug}/chat` | Conversa com uma receita, transmitida ao vivo |
| `GET /health`, `GET /ready` | Estado do processo e do acervo |

## Busca

```bash
curl "http://127.0.0.1:8000/api/search?q=salmao&cuisine=g-nordic&protein_min=25&kcal_max=500"
```

Parâmetros: `q`, `tag`, `protein` e `cuisine` (podem se repetir), `kcal_max`, `protein_min`, `fat_max`, `carbs_max`, `minutes_max`, `sort` (`proteina`, `calorias`, `tempo`), `page`, `size`.

## Respostas ao vivo

As duas rotas de IA respondem com *server-sent events*. Cada linha `data:` é um objeto JSON com uma chave:

| Chave | Significado |
|---|---|
| `step` | Um agente começou: `planner`, `writer` ou `verifier` |
| `found` | As receitas, antes de qualquer texto |
| `text` | Mais uma frase conferida. Junte ao fim |
| `replace` | Descarte o que foi mostrado e mostre isto |
| `result` | O fim, com a resposta inteira e o tempo |
| `error` | A IA não respondeu |

```bash
curl -N -X POST http://127.0.0.1:8000/api/ask -H "Content-Type: application/json" \
  -d '{"question": "jantar leve com peixe", "lang": "pt"}'
```

## Contas

A sessão fica num cookie. As rotas de `/api/admin` pedem o papel de administrador. Pedidos vindos de outro site são recusados.

| Rota | O que faz |
|---|---|
| `GET /api/account` | Quem está conectado e os jeitos de entrar |
| `POST /api/account` | Criar conta: `name`, `email`, `password` |
| `PATCH /api/account` | Mudar o nome |
| `POST /api/account/delete` | Apagar a conta: `password` |
| `POST /api/account/login`, `/logout` | Entrar e sair |
| `PUT /api/account/email`, `/password` | Trocar e-mail ou senha |
| `POST /api/account/email/confirm`, `/password/forgot`, `/password/reset` | Links enviados por e-mail |
| `GET /api/account/export` | Baixar os dados |
| `GET, POST /api/account/saved`, `DELETE /api/account/saved/{slug}` | Receitas salvas |
| `DELETE /api/account/links/{provider}` | Desligar um serviço |
| `GET /auth/{provider}` | Começar a entrada com `google`, `facebook`, `linkedin` ou `apple` |
| `GET, POST /api/admin/users` | Listar e cadastrar usuários |
| `PATCH, DELETE /api/admin/users/{id}` | Editar, suspender e apagar |

Os erros trazem `detail`, com a mensagem, e `code`, com um nome fixo.
