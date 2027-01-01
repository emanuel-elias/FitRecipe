# A solução

O FitRecipe ajuda quem treina ou cuida da alimentação a responder uma pergunta simples: **o que eu posso comer hoje que caiba na minha dieta?** A pessoa escreve do jeito que fala, e o site mostra receitas do mundo todo com porções, calorias e macros, por porção e no total.

![Arquitetura: aparelhos, servidor, dados e modelos de IA](../_static/arquitetura.svg)

## O problema e a resposta

| Problema | Como o projeto resolve |
|---|---|
| Muitos sites de receita não mostram a nutrição | Nenhuma receita entra sem porções, calorias, proteína, carboidrato e gordura |
| Filtros comuns não entendem uma frase | Regras em português e inglês leem limites, restrições, cozinhas e exclusões |
| Uma IA pode inventar números | O código compara cada número com a receita antes de mostrar a frase |
| Respostas de IA demoram | As receitas aparecem antes, e a IA escreve aos poucos |
| Modelos pagos custam caro | O mesmo site funciona sem IA, com modelos gratuitos ou com a nuvem |

## Como a IA trabalha

A ideia central é **usar o modelo só onde ele faz diferença**. A busca, os filtros, a ordem e a conferência dos números são código comum. Isso é um RAG (geração com apoio de busca): o modelo escreve só a partir das receitas que a busca encontrou.

Uma pergunta como "jantar com frango, rico em ferro e com menos de 500 kcal" passa por estas etapas:

1. **Regras** transformam a frase em filtros: frango, rica em ferro, até 500 kcal.
2. **Busca** filtra as 166.440 receitas e põe na frente as que têm mais proteína, menos gordura e menor carga glicêmica. Os cartões já aparecem na tela.
3. **Writer**, o modelo de linguagem, recebe as 4 melhores e explica a escolha.
4. **Guard**, que é código, confere cada frase. Um número que não está na receita derruba a frase.
5. **Verifier**, um segundo modelo, só entra em assunto de saúde ou segurança alimentar. Se ele recusar, a pessoa vê um aviso para procurar um profissional.

O **planner**, outro modelo, só é chamado quando as regras acham menos de 3 receitas.

| Perfil | Modelos | Custo |
|---|---|---|
| `offline` | Nenhum. Regras simples respondem | Gratuito |
| `ollama` | Qwen 3.5 escreve, Llama 3.2 confere, na sua máquina | Gratuito |
| `huggingface` | Modelos abertos hospedados | Cota gratuita pequena |
| `cloud` | Claude, com GPT e Gemini opcionais | Pago por uso |

Cada papel tem uma lista de modelos: se o primeiro falhar, o próximo responde. A troca é feita no arquivo `models.yaml`, sem mexer no código. Veja [Modelos de IA](modelos.md) e [Arquitetura](arquitetura.md).

## Onde funciona

É um site que também se instala como aplicativo (PWA). Um só código atende todos os aparelhos.

| Aparelho | Como a tela se organiza | Como instalar |
|---|---|---|
| Celular Android | Abas embaixo | **Instalar app**, no menu do navegador |
| iPhone | Abas embaixo | **Compartilhar** e **Adicionar à Tela de Início** |
| Tablet Android e iPad | Trilho de ícones na lateral | O mesmo de cada sistema |
| Windows, macOS e Linux | Barra lateral com nomes | Ícone de instalar na barra de endereço, no Chrome ou no Edge |

As receitas salvas e as que você já abriu funcionam sem internet. A instalação pede um endereço com HTTPS.

:::{note}
As telas foram testadas no Chromium, em larguras de 320 a 1.280 pixels. Falta testar em aparelhos físicos, no Safari e no Firefox. O projeto ainda não está na Play Store: os passos estão em [Aplicativo](aplicativo.md).
:::

## Acessibilidade

A interface segue como meta as diretrizes WCAG 2.2, nível AA: funciona pelo teclado, conversa com leitores de tela e tem uma página para mudar o tamanho, o contraste e as animações. Os detalhes e o que falta testar estão em [Acessibilidade](acessibilidade.md).

## Recursos utilizados

| Recurso | Para que serve aqui |
|---|---|
| Python e FastAPI | Servidor e API |
| SQLite com FTS5 e NumPy | Acervo e busca, com mediana de 4 ms |
| Ollama, Claude, GPT, Gemini e Hugging Face | Modelos de linguagem, à escolha |
| JavaScript puro e service worker | Página, aplicativo e uso sem internet |
| OAuth 2.0, OpenID Connect e scrypt | Contas por Google, Facebook, LinkedIn, Apple e e-mail |
| Docker e Docker Compose | O site e os modelos sobem com um comando |
| Kubernetes, com Kustomize | O site em um cluster, com verificação de saúde, HTTPS e volume para as contas |
| GitHub Actions | Testes a cada envio e publicação desta documentação |
| pytest, Ruff e Sphinx | Testes, estilo do código e documentação |

## Para a melhor experiência

| Parte | Recomendado |
|---|---|
| Navegador | Uma versão atual do Chrome, Edge, Safari ou Firefox |
| Instalação | Instale como aplicativo, para abrir em tela cheia e sem internet |
| IA em um site público | Perfil `cloud`. Não exige placa de vídeo |
| IA em casa | Perfil `ollama`. Com uma placa de vídeo de 8 GB, use `ollama-8gb` |
| Servidor | Cerca de 1 GB de memória para o site, sem contar os modelos |
| Um servidor só | Docker. É o caminho mais simples |
| Já tem um cluster | Kubernetes, com os arquivos da pasta `k8s/` |

## Passo a passo

**Para colocar no ar**, siga [Começar](comecar.md) na sua máquina ou [Publicar](publicar.md) em um servidor. O caminho mais curto é:

```bash
docker compose up demo      # abra http://127.0.0.1:8000
```

**Para usar:**

1. **Busque.** Escreva o que quer comer, como "frango com mais de 30 g de proteína sem lactose".
2. **Filtre.** Escolha a proteína, o país, o nutriente em **Rica em** e os limites de calorias e macros.
3. **Abra a receita.** Veja as porções, a nutrição e os ingredientes. Mude quantas porções você vai comer, e a coluna **Você** faz a conta.
4. **Pergunte.** Peça uma troca de ingrediente ou uma dica de preparo na conversa ao lado.
5. **Salve.** Toque no coração. Com uma conta, a receita aparece em todos os seus aparelhos.
6. **Vá à origem.** No fim da página está o link do site de onde a receita veio.
7. **Ajuste a tela.** Em **Acessibilidade**, no rodapé, mude o tamanho, o contraste e as animações.

O guia completo está em [Usar o site](usar.md).

## Limites conhecidos

- A nutrição é aproximada. Vitaminas, minerais e índice glicêmico são estimados pelos ingredientes.
- As etiquetas de restrição não valem como garantia para alérgicos.
- Das 166.440 receitas, a maioria mostra os dados e leva ao site original para o preparo.
- As contas ficam em um arquivo SQLite, então o site roda em um servidor por vez.
