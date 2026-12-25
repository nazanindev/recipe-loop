# recipe-loop

Pick a dish. This lines up 20 to 30 real recipes for it, shows where they agree and where they split, and lets you choose a side on each question. The recipe updates as you choose. After you cook it, you say how it came out, and it suggests one or two changes for the next version.

![The birria page: each question shows how many recipes take each side, with the resulting recipe on the right](screenshot.png)

There are four dishes so far. Clone the repo and open one in a browser. The pages work offline and need no server.

- `data/birria/index.html`: 30 recipes, 9 of them in Spanish
- `data/abgoosht/index.html`: 30 recipes, 11 of them in Farsi
- `data/apple-pie/index.html`: 26 recipes
- `data/ribeye/index.html`: 22 recipes

## How it works

An AI (Claude) reads the recipe pages and writes down what each one says, next to the exact words it came from. Ordinary code does the rest: it checks that every quote is on its page, does the counting, and works out the amounts. If a quote isn't on the page, the build stops.

The amounts are the middle value across the recipes, scaled to your meat or your pan. Explanations are marked as coming from the recipes, as something the sources disagree on, or as a guess.

In the birria and apple pie, every method step also has to quote a recipe or be marked as a guess. The other two don't have that yet.

## Running it

It needs Python 3 and nothing else.

    python3 -I fetch.py data/birria      # download the pages in urls.txt
    python3 -I analyze.py data/birria    # check quotes, count, write dish.json
    python3 -I build.py data/birria      # write index.html

`analyze.py` needs the downloaded pages, so run `fetch.py` first. The pages aren't in this repo because they belong to other people. If a site has changed or blocks the download, its quotes will fail the check.

## Adding a dish

Make a folder in `data/` with three files:

- `urls.txt`: the pages to read, one `id url` per line.
- `recipes.txt`: what each recipe says, with a quote for each value.
- `def.json`: the questions, explanations, ingredients and method steps.

The scripts and `page.html` are the same for every dish. The four here are the best guide to the format.

## After you cook

Press "Copy for Claude" on the page to copy your choices, and save them as version 1 with `loop.py save`. After that, `loop.py propose` takes your feedback and at most two changes, each with a reason, and counts how many recipes back each one. Nothing is saved until you run `loop.py accept`. Your versions and notes go in `history.json`, and `mine.html` is the page that shows them. Git ignores both, so they stay on your computer. The comment at the top of `loop.py` shows the exact commands.

## Limits

- The recipes are whatever a web search found and the sites allowed, so the counts describe these recipes and not everyone who cooks the dish.
- Each choice starts on its most common answer. Put together, that can be a recipe nobody has cooked.
- Each quote is checked against its page. Whether the AI understood it correctly is not.
