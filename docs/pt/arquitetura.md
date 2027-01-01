# Arquitetura

O projeto parte do LupaRAG, com os agentes reorganizados para a primeira palavra chegar o quanto antes.

```text
pergunta ─► regras ─► busca ─► cartões na tela ─► writer ─► conferência por código ─► frase na tela
             <1 ms     ~1 ms                        │              (a cada frase)
                │                                   └─► verifier, só em assunto de risco
                └─► planner, só se acharam menos de 3 receitas
```

## O que mudou em relação ao LupaRAG

| No LupaRAG | Aqui | Por quê |
|---|---|---|
| Planner em toda pergunta | Regras primeiro, modelo só quando elas não bastam | Uma chamada a menos no caminho comum |
| Resposta inteira de uma vez | Transmitida frase a frase | A leitura começa antes de o texto acabar |
| Verifier em toda resposta | Código em todas as frases, modelo só em saúde e segurança | O código confere números em menos de 1 ms |
| Rascunho recusado vira "não sei" | A resposta é refeita com os dados do acervo | Quem busca sempre recebe uma recomendação |

## Os agentes

| Papel | Arquivo | O que faz |
|---|---|---|
| Regras | `query.py` | Lê limites, restrições, cozinhas, proteínas e exclusões, em português e inglês |
| Planner | `pipeline.py` | Traduz em filtros o que as regras não entenderam |
| Retriever | `index.py` | Filtra e ordena as receitas |
| Writer | `pipeline.py` | Recomenda ou responde sobre a receita |
| Guard | `guard.py` | Confere cada frase antes de mostrá-la |
| Verifier | `pipeline.py` | Segunda opinião quando há risco, como alergia, gravidez ou carne malpassada |

## A conferência

Cada frase precisa passar por estas regras para aparecer:

- Na busca, todo número existe nas receitas que o modelo recebeu.
- Na conversa, todo número de calorias ou nutrientes existe na receita, ou a frase diz que é uma estimativa.
- Nenhuma frase promete que um prato é seguro para quem tem alergia.

Uma recomendação que não cita nenhuma das receitas recebidas é descartada e refeita com os dados.

Em assunto de risco, nada aparece até o verifier aprovar. Se ele recusar ou falhar, a pessoa vê um aviso para procurar um profissional.

## A busca

O acervo é um arquivo SQLite. Ao abrir, calorias, macros e etiquetas vão para vetores na memória, e cada etiqueta vira uma máscara de bits. Um filtro é uma operação sobre esses vetores. As palavras usam o índice FTS5, e as listas mais pedidas ficam em cache. Quando poucas palavras combinam, a busca por sentido completa o resultado, se estiver ligada.

Se nada atende a todos os filtros, a busca solta as palavras, avisa na tela e mantém os limites numéricos.

## Por que não Rust

Medido com o acervo completo, em um servidor de 4 núcleos e um só processo:

| Medida | Tempo |
|---|---|
| Busca dentro do programa, já aquecida | 0,4 a 1,5 ms |
| Busca pela rede, uma pessoa por vez | mediana de 4 ms, p95 de 14 ms |
| 16 pessoas ao mesmo tempo | 620 buscas por segundo, mediana de 22 ms |
| Abrir o acervo | 0,4 s |

As partes pesadas já rodam em C, dentro do SQLite e do NumPy. O tempo que a pessoa sente é o do modelo de IA, e trocar a linguagem do servidor não mudaria isso. `--workers` usa os outros núcleos.

## Outros cuidados com a velocidade

- Perguntas repetidas voltam do cache por 7 dias.
- A receita vem no começo do pedido ao modelo, para aproveitar o cache de prefixo do provedor.
- O modelo recebe só 4 receitas e só os campos necessários.
- As páginas usam ETag, as fotos são WebP e as fontes vêm do próprio site.

## Segurança

- O texto das receitas vai para o modelo como dado, com a ordem de ignorar instruções dentro dele.
- A página tem política de conteúdo restrita e não carrega nada de outros domínios.
- Há limite de perguntas à IA por endereço. O endereço é guardado como código embaralhado, e não como texto.
