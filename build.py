"""usage: python3 -I build.py data/<dish>   -> data/<dish>/index.html
If you have restrictions (restrictions.txt) or saved versions (history.json), your page is mine.html instead.
Git ignores mine.html and both of those files."""
import json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import restrict
def page(d,history="[]",names=()):
    s=(Path(__file__).parent/"page.html").read_text(); js=lambda x: json.dumps(x,ensure_ascii=False).replace("</","<\\/")
    F,D=(json.loads((d/f).read_text()) for f in("def.json","dish.json"))
    if names: restrict.ready(F,D,names)
    for tag,v in(("/*DATA*/",js(D)),("/*DEF*/",js(F)),("/*HISTORY*/",history),("/*MINE*/",js(dict(names=names,bans=restrict.bans(names))))):
        a,b=s.split(tag); s=a+v+b
    return s
if __name__=="__main__":
    d=Path(sys.argv[1]); h=d/"history.json"; names=restrict.mine(); out=d/"mine.html"
    (d/"index.html").write_text(page(d))
    if h.exists() or names: out.write_text(page(d,js if (js:=h.read_text().replace("</","<\\/") if h.exists() else "") else "[]",names)); print("your page:",out)
    elif out.exists(): out.unlink()
