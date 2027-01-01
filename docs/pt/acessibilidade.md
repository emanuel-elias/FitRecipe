# Acessibilidade

A meta é a [WCAG 2.2](https://www.w3.org/TR/WCAG22/), nível AA, em todas as telas, nos dois idiomas.

![Página de acessibilidade, com tamanho, contraste e animações](../_static/acessibilidade.webp)

## Ajustes no site

Abra **Acessibilidade**, no rodapé, ou vá direto a `/acessibilidade`. As escolhas ficam guardadas no aparelho.

| Ajuste | Opções |
|---|---|
| Tamanho de tudo na tela | Normal, grande (115%) e muito grande (130%) |
| Contraste | Normal e alto. Também liga sozinho quando o aparelho pede mais contraste |
| Animações | Como no aparelho, ou desligadas |

O tema claro ou escuro segue o do aparelho.

## Pelo teclado

| Tecla | O que faz |
|---|---|
| Tab e Shift + Tab | Passam pelos botões, links e campos |
| Enter no primeiro Tab | Pula o menu e vai para o conteúdo |
| Espaço | Marca ou desmarca um filtro |
| Setas | Mudam os limites de calorias e macros |
| Esc | Fecha as janelas |

## Com leitor de tela

- Cada página tem regiões, títulos em ordem e idioma declarado.
- Ao filtrar, o leitor anuncia quantas receitas sobraram, e o foco continua no filtro.
- Os limites são lidos com a unidade, como "até 500 kcal".
- A resposta da IA é anunciada quando termina, e não palavra por palavra.
- Proteína, carboidrato e gordura têm nome e número, além da cor.

## O que foi testado

| Teste | Resultado |
|---|---|
| [axe-core](https://github.com/dequelabs/axe-core) em 54 combinações de tela, largura, tema e contraste | Nenhuma violação |
| Navegação por teclado na busca e nos filtros | Passou |
| Larguras de 320 a 1.280 pixels, nos três tamanhos | Sem rolagem lateral |

Um teste automático encontra só parte dos problemas. Ainda falta usar o site com NVDA, TalkBack e VoiceOver, e ouvir pessoas com deficiência.
