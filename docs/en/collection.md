# Collection

## Sources

| Source | Recipes | What the site shows |
|---|---|---|
| [Food.com](https://www.kaggle.com/datasets/irkaal/foodcom-recipes-and-reviews) | 128,614 | Name, author, servings, time, nutrition, ingredients without amounts and a link to the original |
| [Allrecipes](https://huggingface.co/datasets/Shengtao/recipe) | 11,742 | The same |
| [Open Recipes](https://huggingface.co/datasets/napsternxg/openrecipes-20170107-061401-recipeitems), by Fictive Kin, CC BY 3.0: BBC Good Food, Epicurious, BBC Food, Williams Sonoma, Jamie Oliver and 13 more sites | 3,668 | The same, with estimated nutrition |
| [Archana's Kitchen](https://www.kaggle.com/datasets/sukhmandeepsinghbrar/indian-food-dataset) | 1,550 | The same, with estimated nutrition |
| English [Wikibooks Cookbook](https://en.wikibooks.org/wiki/Cookbook:Table_of_Contents) | 622 | Full recipe, CC BY-SA 4.0 |
| Wikibooks cookbooks in Portuguese, Spanish, French, German, Italian, Dutch and Russian | 380 | Full translated recipe, CC BY-SA 4.0 |
| [Povarenok.ru](https://huggingface.co/datasets/d0rj/povarenok_recipes_detail), in Russian | 16,416 | The same, translated |
| [RecetasDeLaAbuela](https://huggingface.co/datasets/somosnlp/RecetasDeLaAbuela): RecetasGratis and 5 more sites in Spanish | 3,319 | The same, translated and with estimated nutrition |
| FitRecipe | 129 | Full recipe, all rights reserved |

Every recipe ends with a link to the page it came from.

:::{important}
These sets were published under open licenses by whoever gathered the data, not by the recipes' authors. So the method, amounts, description and photos are not copied: the site takes people to the original.
:::

## What stays out

- **No servings or no nutrition.** No recipe gets in without servings, calories, protein, carbs and fat.
- **Numbers that do not add up.** Calories have to match the macros.
- **Not fit enough.** The fitness score (`classify.py`) weighs protein, fiber, saturated fat, sugar and sodium. Scores from 50 up get in.
- **Poorly rated.** On Food.com the rating has to be 4 or more. Unrated recipes get in too, but show up later.

## Sources that cannot be stored

| Source | Reason |
|---|---|
| FatSecret | The [API terms](https://platform.fatsecret.com/docs/guides/storable-data) only allow storing recipe ids. Everything else may be kept for 24 hours at most |
| Sites and apps without an open license | The text and photos belong to their authors |

To connect FatSecret, the way is to query its API on each search, with a key and attribution, storing nothing.

## Nutrition

- **Food.com, Allrecipes and Povarenok.ru:** calories and macros are the ones published by the source.
- **Other sources:** everything is calculated from the ingredients, with the public domain USDA SR28 table.
- A calculated recipe gets in only with at least 80% of its ingredients weighed. In translated ones, every ingredient has to be recognised.

Each recipe page says which case applies.

- **Vitamins and minerals:** always estimated from the ingredients. They stay blank when the source's list does not match its published nutrition.
- **Acai:** the USDA table does not have the pulp, so the values come from TACO, by Unicamp, Brazil.

## Glycemic index and load

The indexes of 42 foods come from [Atkinson and colleagues, 2008](https://pmc.ncbi.nlm.nih.gov/articles/PMC2584181/). The others are approximations from a similar food. The file `data/reference/glycemic.txt` marks them with `=` and `~`.

A recipe's index is the average of its ingredients weighted by the carbs of each one, and only shows when 80% of those carbs are known. Cooking, ripeness and fat change the real value: use it to compare recipes, not to work out insulin doses.

## Translation

The English and Portuguese of everything are stored in the database. Nothing is translated while people browse. Portuguese comes, in this order, from:

1. An ingredient dictionary (`ingredients_pt.py`) and a title grammar (`titles_pt.py`), made for cooking.
2. Open Firefox Translations models, for the method and whatever the dictionary does not cover.

The site says when a text was machine translated.

## Photos

Photos come from [Open Images](https://storage.googleapis.com/openimages/web/index.html): they were published on Flickr under CC BY 2.0, and the recipe page shows the author and the link. They show a dish of the same kind, not the dish made with that recipe, so they are marked as **illustrative photos**. Vegetarian recipes never get a photo of a meat dish.

The choices live in `data/reference/photo_choice.json` and the rules for each dish in `data/reference/dishes.txt`.

## The database format

The repository carries `data/recipes.db.xz`, at 35 MB. The first time the site starts, it becomes `data/recipes.db`, a 209 MB SQLite file ready for search. That takes about 2 seconds.

Parquet was measured and is used for analysis, not for the site:

| | SQLite | Parquet |
|---|---|---|
| Size, recipes only | 22 MB as `.xz` | 19 MB |
| Open one recipe | 0.02 ms | 54 ms |
| Word index for search | Yes | No |
| Extra server dependency | None | `pyarrow`, 186 MB |

The rest of the 35 MB is the index. It stores which column each word is in, without its position, so compound terms such as "brown rice" are also stored as a single word. Recipe names have their own index, with positions.

To study the data in pandas, Polars or DuckDB:

```bash
pip install -e ".[data]" duckdb
python scripts/export_parquet.py        # creates data/receitas.parquet, 19 MB
```

```python
import duckdb
duckdb.sql("""
  SELECT unnest(cuisines) AS country, count(*) AS recipes, round(avg(protein), 1) AS protein
  FROM 'data/receitas.parquet' GROUP BY 1 HAVING count(*) > 500 ORDER BY 3 DESC
""")
```

The file stays out of Git. Do not publish it as a dataset: most recipes belong to third parties.

## Rebuilding the database

```bash
pip install -e ".[data]"
python scripts/import_foodcom.py recipes.parquet
python scripts/import_web.py --allrecipes allrecipes.csv --openrecipes openrecipes.json.gz --indian IndianFoodDatasetCSV.csv
python scripts/import_global.py --recetas recetasdelaabuela.csv --povarenok part1.parquet part2.parquet
python scripts/import_wikibooks.py enwikibooks-latest-pages-articles.xml.bz2
python scripts/import_wikibooks_world.py de=dewikibooks.xml.bz2 es=eswikibooks.xml.bz2
python scripts/translate.py         # needs Node 20 or newer
python scripts/fetch_photos.py      # streams 2.7 GB of credits, nothing kept on disk
python scripts/build_db.py
```

The Wikibooks files are at <https://dumps.wikimedia.org>.
