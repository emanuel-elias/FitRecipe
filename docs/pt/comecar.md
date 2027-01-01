# Começar

Você precisa de Python 3.11 ou mais novo.

## Com o instalador

```bash
git clone https://github.com/emanuel-elias/FitRecipe && cd FitRecipe
bash setup.sh --start                                         # Linux e macOS
powershell -ExecutionPolicy Bypass -File setup.ps1 -Start     # Windows
```

| Linux e macOS | Windows | O que faz |
|---|---|---|
| (nada) | (nada) | Instala tudo e deixa a busca pronta, sem IA |
| `--ollama` | `-Ollama` | Baixa os modelos gratuitos e liga a IA local |
| `--cloud` | `-Cloud` | Escolhe a IA na nuvem. Falta só a chave no `.env` |
| `--dev` | `-Dev` | Instala também os testes e a documentação |
| `--start` | `-Start` | Abre o site no fim |

Pode rodar de novo quando quiser: o seu `.env` e as contas continuam lá. No Windows, o instalador usa o `winget` para instalar o Python ou o Ollama, se faltarem.

## À mão

```bash
git clone https://github.com/emanuel-elias/FitRecipe && cd FitRecipe
python -m venv .venv && source .venv/bin/activate   # no Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
cp .env.example .env
```

## Sem IA

```bash
FIT_PROFILE=offline fitrecipe serve
```

Abra <http://127.0.0.1:8000>. A busca, os filtros e as receitas funcionam por completo. O chat responde com regras simples. Na primeira vez o programa descompacta o acervo, o que leva alguns segundos.

## Com IA na sua máquina

Instale o [Ollama](https://ollama.com) e baixe os modelos do perfil padrão:

```bash
ollama pull qwen3.5:2b
ollama pull qwen3.5:4b
ollama pull llama3.2:3b
fitrecipe serve
```

## Com IA na nuvem

Coloque uma chave no `.env` e escolha o perfil `cloud`:

```bash
pip install -e ".[cloud]"
echo "FIT_PROFILE=cloud" >> .env
echo "ANTHROPIC_API_KEY=sua-chave" >> .env
fitrecipe serve
```

`fitrecipe models` mostra quais modelos estão prontos em cada perfil.

## Com Docker

```bash
docker compose up demo   # sem IA
docker compose up app    # com Ollama; baixa alguns GB na primeira vez
```
