# recipe-loop

Look up any dish and you get 30 recipes that disagree. This lines them up, shows how many take each side of every question, and builds a recipe from the sides you pick.

![A dish page: each question shows how many recipes take each side, with the resulting recipe on the right](screenshot.png)

## Make one for your dish

You need Python 3, and an AI that can read web pages and write files. I used Claude Code.

1. Make a folder, `data/your-dish/`, and list the recipe pages in `urls.txt`, one `id url` per line. 20 to 30 is a good number. Include recipes in the dish's own language if you can.
2. Download them:

       python3 -I fetch.py data/your-dish

3. Have the AI read the pages and write two files. `recipes.txt` holds what each recipe says, with the exact words next to every value. `def.json` holds the questions, ingredients and method steps. `data/birria/` is a finished example to copy the format from.
4. Check the quotes, count everything and build the page:

       python3 -I analyze.py data/your-dish
       python3 -I build.py data/your-dish

5. Open `data/your-dish/index.html`.

## Why not just ask an AI for a recipe

You'd get one answer and no sign of what it left out. Here the AI only reads. Code does the counting and works out the amounts, and the build stops if a quote isn't on the page it came from. Click any dot to see what that recipe says. Explanations are marked as coming from the recipes, as something the sources disagree on, or as a guess.

## Changing it after you cook

`loop.py` keeps versions of your recipe, with at most two changes at a time and a reason for each. The comment at the top of the file has the commands. Your versions stay on your computer, because git ignores them.

## Limits

- The counts describe the recipes you gave it, not everyone who cooks the dish.
- Each choice starts on its most common answer. Put together, that can be a recipe nobody has cooked.
- Code checks that each quote is on its page. It can't check that the AI understood it.
- The downloaded pages aren't in this repo because they belong to other people. To rebuild an example, run `fetch.py` on it first. Some sites may have changed or may block the download.
