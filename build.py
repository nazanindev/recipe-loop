"""usage: python3 -I build.py data/<dish>   -> data/<dish>/index.html
If you have saved versions (history.json), they go in mine.html instead. Git ignores both of those files."""
import json, sys
from pathlib import Path
d=Path(sys.argv[1]); js=lambda f: json.dumps(json.loads((d/f).read_text()),ensure_ascii=False).replace("</","<\\/")
def page(out,history):
    s=(Path(__file__).parent/"page.html").read_text()
    for tag,v in(("/*DATA*/",js("dish.json")),("/*DEF*/",js("def.json")),("/*HISTORY*/",history)):
        a,b=s.split(tag); s=a+v+b
    (d/out).write_text(s)
page("index.html","[]")
if (d/"history.json").exists(): page("mine.html",js("history.json"))
