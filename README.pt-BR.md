<div align="center">

<img src="src/fitrecipe/ui/icon.svg" width="112" alt="">

# FitRecipe

**Receitas fitness do mundo todo, com calorias e macros em cada uma. Busque, filtre e converse com a receita, no celular, no tablet ou no computador.**

[![Read in English](https://img.shields.io/badge/English-ffc629?style=for-the-badge)](README.md) [![Documentação](https://img.shields.io/badge/Documenta%C3%A7%C3%A3o-33132f?style=for-the-badge)](https://emanuel-elias.github.io/FitRecipe/docs-fitrecipe/pt/)

![CI](https://github.com/emanuel-elias/FitRecipe/actions/workflows/ci.yml/badge.svg) ![IA generativa multiagente](https://img.shields.io/badge/multiagente-IA%20generativa-b3261e) ![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-33132f) ![Todos os direitos reservados](https://img.shields.io/badge/licen%C3%A7a-todos%20os%20direitos%20reservados-ffc629)

![Primeira página do FitRecipe, com pratos de vários países](docs/_static/inicio.webp)

<img src="docs/_static/celular.webp" width="24%" alt="Primeira página no celular"> <img src="docs/_static/receita-celular.webp" width="24%" alt="Receita no celular"> <img src="docs/_static/tablet.webp" width="39%" alt="Filtro de nutrientes no tablet">

</div>

## O que ele faz

- **Busca em português e inglês.** Entende frases como "frango com mais de 30 g de proteína sem lactose".
- **Nutrição completa.** Toda receita mostra porções, calorias, proteína, carboidrato e gordura, por porção e no total.
- **Filtro por nutriente.** Receitas ricas em ferro, magnésio, vitamina C ou qualquer outro entre 13 vitaminas, 9 minerais e fibras.
- **Ordem pensada para dieta.** Mais proteína, menos gordura e menor carga glicêmica aparecem primeiro.
- **Outros filtros.** Tipo de proteína, calorias, macros, snack proteico, restrições e país.
- **166.440 receitas de 101 países.** Cada uma termina com o link da página de onde veio.
- **Conversa com a receita.** Trocas, técnica, porções e conservação, com a resposta aparecendo frase a frase.
- **Contas.** Cadastro por e-mail ou com Google, Facebook, LinkedIn e Apple. As receitas salvas acompanham a pessoa, e há uma tela para administrar usuários.
- **Aplicativo.** Instala no Android, no iPhone e no computador. As receitas salvas abrem sem internet.
- **Rápido.** A busca responde em cerca de 4 ms. Os cartões aparecem antes de a IA começar a escrever.

## Como usar

1. **Busque** do seu jeito: "frango com mais de 30 g de proteína sem lactose".
2. **Filtre** por proteína, país, nutriente, calorias e macros.
3. **Abra a receita** e diga quantas porções vai comer. O site faz a conta.
4. **Pergunte à IA** sobre trocas, preparo ou conservação.
5. **Salve** no coração. Com uma conta, ela aparece em todos os seus aparelhos.
6. **Instale como app** pelo menu do navegador. No iPhone, use **Compartilhar** e **Adicionar à Tela de Início**.

O documento [A solução](docs/pt/solucao.md) explica o projeto inteiro: IA, arquitetura, aparelhos, recursos e recomendações.

## Onde funciona

| Aparelho | Tela |
|---|---|
| Celular Android e iPhone | Abas embaixo |
| Tablet Android e iPad | Trilho de ícones na lateral |
| Windows, macOS e Linux | Barra lateral |

As telas foram testadas no Chromium, de 320 a 1.280 pixels. Falta testar em aparelhos físicos, no Safari e no Firefox.

## Acessibilidade

O site funciona pelo teclado, conversa com leitores de tela e tem uma página para mudar o tamanho, o contraste e as animações. O teste automático com axe-core não achou violações da WCAG 2.2 AA em 54 combinações de tela. Falta o teste com leitores de tela reais. Veja [Acessibilidade](docs/pt/acessibilidade.md).

<img src="docs/_static/acessibilidade.webp" width="60%" alt="Página de acessibilidade, com tamanho, contraste e animações">

## Rodar

Estes passos são para o autor e para quem tiver autorização por escrito. Veja [Licença](#licença).

```bash
git clone https://github.com/emanuel-elias/FitRecipe && cd FitRecipe
bash setup.sh --start                                         # Linux e macOS
powershell -ExecutionPolicy Bypass -File setup.ps1 -Start     # Windows
```

O instalador cria o ambiente, instala o [requirements.txt](requirements.txt), prepara o `.env`, abre o acervo e liga o site em <http://127.0.0.1:8000>.

Assim a busca funciona sem nenhum modelo. Para ligar a IA:

| Opção | Como |
|---|---|
| Local e gratuita, com [Ollama](https://ollama.com) | `bash setup.sh --ollama --start` ou, no Windows, `setup.ps1 -Ollama -Start` |
| Nuvem | `bash setup.sh --cloud`, ou `setup.ps1 -Cloud`, e a chave no `.env` |
| Docker | `docker compose up demo` (sem IA) ou `docker compose up app` (com Ollama) |
| Kubernetes | `kubectl apply -k k8s/base`, depois de enviar a imagem e ajustar o domínio. Veja [Publicar](docs/pt/publicar.md#com-kubernetes) |

O cadastro por e-mail já funciona assim. Para ligar Google, Facebook, LinkedIn e Apple, siga [Contas](docs/pt/contas.md).

<img src="docs/_static/entrar.webp" width="60%" alt="Tela de entrada, com Google, Facebook, LinkedIn, Apple e e-mail">

## Arquitetura

![Arquitetura: aparelhos, servidor, dados e modelos de IA](docs/_static/arquitetura.svg)

## Como responde tão rápido

```mermaid
flowchart LR
  Q[Pergunta] --> R[Regras<br>menos de 1 ms] --> S[Busca<br>cerca de 1 ms] --> C[Cartões na tela]
  S --> W[Writer] --> G[Conferência por código] --> F[Frase na tela]
  R -. achou pouco .-> P[Planner] -.-> S
  G -. saúde e segurança .-> V[Verifier] -.-> F
```

No caminho comum, um único modelo é chamado. O código confere os números de cada frase antes de ela aparecer, e um segundo modelo só entra em assuntos de risco. O desenho parte do LupaRAG. Os detalhes estão em [Arquitetura](docs/pt/arquitetura.md).

## De onde vêm as receitas

| Fonte | Receitas | O que o site mostra |
|---|---|---|
| [Food.com](https://www.kaggle.com/datasets/irkaal/foodcom-recipes-and-reviews) | 128.614 | Nutrição, ingredientes sem medida e link para o original |
| [Allrecipes](https://huggingface.co/datasets/Shengtao/recipe) | 11.742 | O mesmo |
| BBC Good Food, Epicurious, BBC Food e mais 15 sites, pelo [Open Recipes](https://huggingface.co/datasets/napsternxg/openrecipes-20170107-061401-recipeitems) (CC BY 3.0) | 3.668 | O mesmo, com nutrição estimada |
| [Archana's Kitchen](https://www.kaggle.com/datasets/sukhmandeepsinghbrar/indian-food-dataset) | 1.550 | O mesmo, com nutrição estimada |
| [Wikibooks](https://en.wikibooks.org/wiki/Cookbook:Table_of_Contents) em 8 idiomas | 1.002 | Receita completa, CC BY-SA 4.0 |
| [Povarenok.ru](https://huggingface.co/datasets/d0rj/povarenok_recipes_detail), da Rússia | 16.416 | O mesmo, traduzido |
| RecetasGratis e mais 5 sites em espanhol, pelo [RecetasDeLaAbuela](https://huggingface.co/datasets/somosnlp/RecetasDeLaAbuela) | 3.319 | O mesmo, traduzido e com nutrição estimada |
| FitRecipe | 129 | Receita completa |

O preparo e as fotos desses sites são dos autores, então não são copiados. As fotos do site são do Open Images (Flickr, CC BY 2.0), com crédito, e mostram um prato do mesmo tipo, marcado como ilustrativo. Veja [Acervo](docs/pt/acervo.md).

## Tecnologia

| Parte | O que usa |
|---|---|
| Servidor | Python, FastAPI, SQLite FTS5 e NumPy |
| IA | Ollama ou APIs, com resposta transmitida e conferida por código |
| Contas | SQLite separado, senhas com scrypt, OAuth 2.0 e OpenID Connect no servidor |
| Página | JavaScript puro, sem framework nem etapa de build, e service worker |
| Dados | Importadores próprios, USDA SR28, TACO e tradução com modelos abertos |
| Infraestrutura | Docker, Docker Compose, Kubernetes com Kustomize e GitHub Actions |
| Qualidade | pytest, Ruff, axe-core, avaliação de buscas e Sphinx |

O caminho até a Play Store está descrito em [Aplicativo](docs/pt/aplicativo.md). Ainda não foi feito.

## Desenvolver

```bash
bash setup.sh --dev && source .venv/bin/activate   # no Windows: setup.ps1 -Dev
pytest -q                                          # testes
ruff check src scripts tests                       # estilo e segurança
fitrecipe eval --profile offline                   # qualidade da busca
python docs/build.py
```

```text
setup.sh         instalador para Linux e macOS; setup.ps1 para Windows
requirements.txt dependências do site
src/fitrecipe/   API, agentes, busca, contas e página
scripts/         importação, tradução, fotos e montagem do acervo
data/            acervo comprimido, fotos e tabelas de referência
k8s/             arquivos do Kubernetes
docs/            documentação em português e inglês (Sphinx)
evals/ tests/    avaliação de qualidade e testes
```

O passo a passo do repositório, do GitHub Pages e do servidor está em [Publicar](docs/pt/publicar.md).

## Avisos

A nutrição é aproximada, e vitaminas, minerais e índice glicêmico são sempre estimados pelos ingredientes. As etiquetas "sem glúten", "sem lactose", "vegana" e "sem porco nem álcool" vêm da leitura dos ingredientes: não valem como garantia para alérgicos nem como certificação halal. O site não substitui nutricionista nem médico.

## Autor

**Emanuel Elias** · [Site](https://emanuelelias.eng.br/) · [LinkedIn](https://www.linkedin.com/in/emanuel-elias/)

## Licença

© 2026 Emanuel Elias. Todos os direitos reservados. O código está aqui só para leitura, como portfólio: ninguém pode usar, copiar, modificar ou distribuir sem autorização por escrito. O texto completo está em [LICENSE](LICENSE).

O material de terceiros segue a licença de cada um: receitas do Wikibooks sob CC BY-SA 4.0, cada foto sob a licença indicada na página da receita, e a fonte Rethink Sans sob OFL.
