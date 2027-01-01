# Acervo

## Fontes

| Fonte | Receitas | O que o site mostra |
|---|---|---|
| [Food.com](https://www.kaggle.com/datasets/irkaal/foodcom-recipes-and-reviews) | 128.614 | Nome, autor, porções, tempo, nutrição, ingredientes sem medida e link para o original |
| [Allrecipes](https://huggingface.co/datasets/Shengtao/recipe) | 11.742 | O mesmo |
| [Open Recipes](https://huggingface.co/datasets/napsternxg/openrecipes-20170107-061401-recipeitems), da Fictive Kin, CC BY 3.0: BBC Good Food, Epicurious, BBC Food, Williams Sonoma, Jamie Oliver e mais 13 sites | 3.668 | O mesmo, com nutrição estimada |
| [Archana's Kitchen](https://www.kaggle.com/datasets/sukhmandeepsinghbrar/indian-food-dataset) | 1.550 | O mesmo, com nutrição estimada |
| [Wikibooks Cookbook](https://en.wikibooks.org/wiki/Cookbook:Table_of_Contents) em inglês | 622 | Receita completa, CC BY-SA 4.0 |
| Livros de receitas do Wikibooks em português, espanhol, francês, alemão, italiano, holandês e russo | 380 | Receita completa traduzida, CC BY-SA 4.0 |
| [Povarenok.ru](https://huggingface.co/datasets/d0rj/povarenok_recipes_detail), em russo | 16.416 | O mesmo, traduzido |
| [RecetasDeLaAbuela](https://huggingface.co/datasets/somosnlp/RecetasDeLaAbuela): RecetasGratis e mais 5 sites em espanhol | 3.319 | O mesmo, traduzido e com nutrição estimada |
| FitRecipe | 129 | Receita completa, todos os direitos reservados |

Toda receita termina com o link da página de onde veio.

:::{important}
Esses conjuntos foram publicados com licença aberta por quem reuniu os dados, não pelos autores das receitas. Por isso o preparo, as medidas, a descrição e as fotos não são copiados: o site leva a pessoa ao original.
:::

## O que fica de fora

- **Sem porções ou sem nutrição.** Nenhuma receita entra sem porções, calorias, proteína, carboidrato e gordura.
- **Números que não fecham.** As calorias precisam bater com os macros.
- **Pouco fitness.** A nota fitness (`classify.py`) considera proteína, fibra, gordura saturada, açúcar e sódio. Entram notas a partir de 50.
- **Mal avaliadas.** No Food.com, a nota precisa ser 4 ou mais. Receitas sem avaliação também entram, mas aparecem depois.

## Fontes que não dá para guardar

| Fonte | Motivo |
|---|---|
| FatSecret | Os [termos da API](https://platform.fatsecret.com/docs/guides/storable-data) só deixam guardar os códigos das receitas. O resto pode ficar no máximo 24 horas |
| Sites e aplicativos sem licença aberta | O texto e as fotos são dos autores |

Para ligar o FatSecret, o caminho é consultar a API dele a cada busca, com chave e atribuição, sem gravar nada.

## Nutrição

- **Food.com, Allrecipes e Povarenok.ru:** calorias e macros são os publicados pela fonte.
- **Demais fontes:** tudo é calculado pelos ingredientes, com a tabela USDA SR28, de domínio público.
- Uma receita calculada só entra com pelo menos 80% dos ingredientes pesados. Nas traduzidas, todos os ingredientes precisam ser reconhecidos.

A página de cada receita diz qual é o caso.

- **Vitaminas e minerais:** são sempre estimados pelos ingredientes. Ficam em branco quando a lista da fonte não bate com a nutrição publicada.
- **Açaí:** o USDA não tem a polpa, então os valores são da tabela TACO, da Unicamp.

## Índice e carga glicêmica

Os índices de 42 alimentos vêm de [Atkinson e colegas, 2008](https://pmc.ncbi.nlm.nih.gov/articles/PMC2584181/). Os demais são aproximações por alimento parecido. O arquivo `data/reference/glycemic.txt` separa os dois com `=` e `~`.

O índice da receita é a média dos ingredientes, pesada pelo carboidrato de cada um, e só aparece com 80% dele conhecido. Cozimento, maturação e gordura mudam o valor real: serve para comparar receitas, não para calcular dose de insulina.

## Tradução

O inglês e o português de tudo ficam gravados no banco. Nada é traduzido enquanto a pessoa navega. O português vem, nesta ordem:

1. Dicionário de ingredientes (`ingredients_pt.py`) e gramática de títulos (`titles_pt.py`), feitos para cozinha.
2. Modelos abertos do Firefox Translations, para o preparo e o que o dicionário não cobre.

O site avisa quando o texto foi traduzido por máquina.

## Fotos

As fotos vêm do [Open Images](https://storage.googleapis.com/openimages/web/index.html): foram publicadas no Flickr com licença CC BY 2.0, e a página da receita mostra o autor e o link. Elas mostram um prato do mesmo tipo, não o prato feito com aquela receita, e por isso aparecem como **foto ilustrativa**. Receita vegetariana não recebe foto de prato com carne.

As escolhas ficam em `data/reference/photo_choice.json` e as regras de cada prato em `data/reference/dishes.txt`.

## O formato do banco

O repositório leva `data/recipes.db.xz`, com 35 MB. Na primeira vez que o site liga, ele vira `data/recipes.db`, um SQLite de 209 MB pronto para a busca. Isso leva cerca de 2 segundos.

O Parquet foi medido e fica para análise, não para o site:

| | SQLite | Parquet |
|---|---|---|
| Tamanho, só com as receitas | 22 MB em `.xz` | 19 MB |
| Abrir uma receita | 0,02 ms | 54 ms |
| Índice de palavras para a busca | Sim | Não |
| Dependência a mais no servidor | Nenhuma | `pyarrow`, com 186 MB |

O resto dos 35 MB é o índice. Ele guarda em que coluna cada palavra está, sem a posição, e por isso termos compostos como "arroz integral" entram também como uma palavra só. Os nomes das receitas têm um índice próprio, com posição.

Para estudar os dados em pandas, Polars ou DuckDB:

```bash
pip install -e ".[data]" duckdb
python scripts/export_parquet.py        # cria data/receitas.parquet, 19 MB
```

```python
import duckdb
duckdb.sql("""
  SELECT unnest(cuisines) AS pais, count(*) AS receitas, round(avg(protein), 1) AS proteina
  FROM 'data/receitas.parquet' GROUP BY 1 HAVING count(*) > 500 ORDER BY 3 DESC
""")
```

O arquivo fica fora do Git. Não o publique como conjunto de dados: a maior parte das receitas é de terceiros.

## Refazer o banco

```bash
pip install -e ".[data]"
python scripts/import_foodcom.py recipes.parquet
python scripts/import_web.py --allrecipes allrecipes.csv --openrecipes openrecipes.json.gz --indian IndianFoodDatasetCSV.csv
python scripts/import_global.py --recetas recetasdelaabuela.csv --povarenok parte1.parquet parte2.parquet
python scripts/import_wikibooks.py enwikibooks-latest-pages-articles.xml.bz2
python scripts/import_wikibooks_world.py de=dewikibooks.xml.bz2 es=eswikibooks.xml.bz2
python scripts/translate.py         # precisa de Node 20 ou mais novo
python scripts/fetch_photos.py      # lê 2,7 GB de créditos, sem gravar em disco
python scripts/build_db.py
```

Os arquivos do Wikibooks estão em <https://dumps.wikimedia.org>.
