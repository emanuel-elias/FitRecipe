# Modelos de IA

O arquivo `models.yaml` diz qual modelo faz cada tarefa. Troque ali, sem mexer no código.

| Papel | Quando é chamado |
|---|---|
| `writer` | Em toda pergunta. É ele que decide a velocidade |
| `planner` | Só quando a busca por regras acha menos de 3 receitas |
| `verifier` | Só quando o assunto é saúde ou segurança alimentar |
| `embeddings` | Opcional. Completa a busca quando poucas palavras combinam |

Cada papel tem uma lista. O primeiro modelo que funcionar responde, e os seguintes são reserva.

| Perfil | Para quem |
|---|---|
| `offline` | Abrir o site e rodar os testes sem modelo |
| `ollama` | Uso local e gratuito |
| `ollama-8gb` | Placa de vídeo com 8 GB |
| `huggingface` | Modelos abertos hospedados |
| `hybrid` | Local, com reserva hospedada |
| `cloud` | APIs pagas. É o mais indicado para um site público |

## Busca por sentido

```bash
ollama pull qwen3-embedding:0.6b
fitrecipe embed
```

O comando cria um vetor por receita. Ele é demorado, pode ser interrompido e continua de onde parou.

## Medir

```bash
fitrecipe eval --profile ollama     # acerto e tempo até a primeira frase
fitrecipe ask "jantar leve com peixe" --profile ollama
python scripts/bench.py             # velocidade da busca, com o site no ar
```
