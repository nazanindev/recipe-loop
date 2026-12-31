# recipe-loop

Look up any dish and you get dozens of recipes that disagree. This lines them up, shows how many take each side of every question, and builds a recipe from the sides you pick. If there's something you don't eat, it only uses recipes that already leave it out.

![A dish page: each question shows how many recipes take each side, with the resulting recipe on the right](screenshot.png)

## Make one for your dish

You need Python 3 and [Claude Code](https://claude.com/claude-code). Clone this repo, open Claude Code in it, and type:

    /dish ghormeh sabzi

It finds the recipes, reads them, writes the questions, builds the page and opens it. In a test with that dish it took about 10 minutes and used 43 recipes, 14 of them in Persian.

The dish doesn't need a proper name. You can type something like `/dish from scratch oil based chocolate cake`. It decides what counts before it reads any recipes, and the page shows that rule, the recipes that just missed, and what people call the dish.

## If you don't eat something

Tell Claude once, like "I'm vegan" or "no dairy". It saves that in `restrictions.txt`, which stays on your computer, and every dish follows it from then on. It searches for recipes that already fit, and keeps good ones that only need an easy swap, like gluten-free breadcrumbs on top. Click a recipe's dot to see what to swap. If the swap would change the dish, like the flour in a cake, it leaves that recipe out.

It knows vegan, vegetarian, no dairy, no eggs, no gluten, no beef and no pork. It goes by each recipe's ingredient list and isn't meant for allergies.

## How it works

The instructions it follows are in `.claude/skills/dish/SKILL.md`. They're plain text, so another AI that can search the web, write files and run Python should be able to follow them too. I've only tried Claude. `data/birria/` is a finished example with 45 recipes, 15 of them vegan.

## Why not just ask an AI for a recipe

You'd get something like the average of every recipe, and no sign of what it left out. Here you see where the recipes split and choose for yourself. While it builds the page, the AI only reads. Code does the counting and works out the amounts, and the build stops if a quote isn't on the page it came from. Click any dot to see what that recipe says. Explanations are marked as coming from the recipes, as something the sources disagree on, or as a guess.

After you cook, the AI works through what happened with you. In a chat you'd have to keep explaining what you did last time. Here every version is saved with what you said about it and why it changed, so the next fix starts from there.

## After you cook

Tell Claude how it came out. It suggests one or two changes, and saves a new version if you agree. Your versions stay on your computer, because git ignores them.

## Limits

- The counts describe the recipes you gave it, not everyone who cooks the dish.
- Each choice starts on its most common answer. Put together, that can be a recipe nobody has cooked.
- Code checks that each quote is on its page. It can't check that the AI understood it.
- The downloaded pages aren't in this repo because they belong to other people. To rebuild an example, run `fetch.py` on it first. Some sites may have changed or may block the download.
