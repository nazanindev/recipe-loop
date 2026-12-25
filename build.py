"""usage: python3 -I build.py data/<dish>   -> data/<dish>/index.html"""
import json, sys
from pathlib import Path
d=Path(sys.argv[1]); js=lambda f,e="null": (json.dumps(json.loads((d/f).read_text()),ensure_ascii=False) if (d/f).exists() else e).replace("</","<\\/")
s=(Path(__file__).parent/"page.html").read_text()
for tag,v in(("/*DATA*/",js("dish.json")),("/*DEF*/",js("def.json")),("/*HISTORY*/",js("history.json","[]"))):
    a,b=s.split(tag); s=a+v+b
(d/"index.html").write_text(s)
