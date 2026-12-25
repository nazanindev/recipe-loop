"""Reads restrictions.txt, the list of things you don't eat. One per line: vegan, vegetarian, no dairy, no eggs,
no gluten, no beef, no pork. Every dish follows it. Git ignores the file. No file means no restrictions."""
import sys
from pathlib import Path
MEAT=["meat","beef","pork","fish"]
RULES={"vegan":MEAT+["dairy","eggs","honey"],"vegetarian":MEAT,**{f"no {x}":[x] for x in("dairy","eggs","gluten","beef","pork")}}
def mine():
    f=Path(__file__).parent/"restrictions.txt"
    ls=[" ".join(l.lower().split()) for l in f.read_text().splitlines() if l.strip()] if f.exists() else []
    for l in ls:
        if l not in RULES: sys.exit(f"restrictions.txt says \"{l}\". It only knows: {', '.join(RULES)}")
    return list(dict.fromkeys(ls))
bans=lambda names: sorted({t for n in names for t in RULES[n]})
fits=lambda r,b: not any(r.get("h",{}).get(t,{}).get("w")=="has" for t in b)
def ready(F,D,names):
    """stop if this dish can't be filtered this way yet"""
    miss=[n for n in names if n.removeprefix("no ") not in F.get("diets",[])]
    if miss: sys.exit(f"{F['name']} hasn't been checked for: {', '.join(miss)}. Tag its recipes and add it to \"diets\" first.")
    n=sum(fits(r,bans(names)) for r in D["recipes"])
    if names and not n: sys.exit(f"None of the {len(D['recipes'])} recipes for {F['name']} are {', '.join(names)}. Search for some that are.")
    return n
