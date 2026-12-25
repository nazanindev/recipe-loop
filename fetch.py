"""Fetch recipe pages for a dish: raw html + readable text + schema.org Recipe if present.
usage: python3 -I fetch.py data/<dish>   (reads urls.txt: one `id url` per line)"""
import gzip, html, json, re, sys, time, urllib.parse, urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path

BLOCK = {"p","li","br","div","h1","h2","h3","h4","h5","tr","ul","ol","section","article"}
SKIP = {"script","style","noscript","svg","nav","footer","header","form"}

class Text(HTMLParser):
    def __init__(s):
        super().__init__(); s.out=[]; s.skip=0; s.ld=[]; s.inld=False
    def handle_starttag(s,t,a):
        if t=="script" and dict(a).get("type","").lower()=="application/ld+json": s.inld=True; s.ld.append("")
        if t in SKIP: s.skip+=1
        if t in BLOCK: s.out.append("\n")
    def handle_endtag(s,t):
        if t=="script": s.inld=False
        if t in SKIP and s.skip: s.skip-=1
        if t in BLOCK: s.out.append("\n")
    def handle_data(s,d):
        if s.inld: s.ld[-1]+=d
        elif not s.skip: s.out.append(d)

def find_recipe(x):
    if isinstance(x,list):
        for i in x:
            if r:=find_recipe(i): return r
    elif isinstance(x,dict):
        t=x.get("@type",""); t=t if isinstance(t,list) else [t]
        if "Recipe" in t: return x
        for v in x.values():
            if isinstance(v,(list,dict)) and (r:=find_recipe(v)): return r

def steps(x):
    if isinstance(x,str): return [x]
    if isinstance(x,list): return [s for i in x for s in steps(i)]
    if isinstance(x,dict): return steps(x.get("itemListElement") or x.get("text") or x.get("name") or [])
    return []

clean=lambda s: re.sub(r"\s+"," ",html.unescape(re.sub(r"<[^>]+>"," ",str(s)))).strip()

def download(jobs):
    """One host's pages, in order, a second apart. Hosts run in parallel."""
    for id,url,page in jobs:
        u=urllib.parse.quote(url,safe=":/?=&%#~+")
        try:
            r=urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"recipe-research/0.1","Accept-Encoding":"gzip"}),timeout=20)
            b=r.read()
            page.write_bytes(gzip.decompress(b) if b[:2]==b"\x1f\x8b" else b)
        except Exception as e:
            print(f"{id:18} FAILED {e}")
        time.sleep(1)

def main(d):
    raw=d/"raw"; raw.mkdir(exist_ok=True)
    rows=[l.split(None,1) for l in (d/"urls.txt").read_text().splitlines() if l.strip() and not l.startswith("#")]
    hosts=defaultdict(list)
    for id,url in rows:
        page=raw/f"{id}.html"
        if not page.exists(): hosts[urllib.parse.urlsplit(url).netloc].append((id,url.strip(),page))
    with ThreadPoolExecutor(8) as ex: list(ex.map(download,hosts.values()))
    for id,url in rows:
        page=raw/f"{id}.html"
        if not page.exists(): continue
        p=Text(); p.feed(page.read_bytes().decode("utf-8","replace"))
        rec=None
        for l in p.ld:
            try: rec=rec or find_recipe(json.loads(l,strict=False))
            except ValueError: pass
        text="\n".join(t for t in (re.sub(r"\s+"," ",x).strip() for x in "".join(p.out).split("\n")) if t)
        if rec:
            ing=rec.get("recipeIngredient") or []
            head="# STRUCTURED\ntitle: %s\nyield: %s\ntime: %s\n## ingredients\n%s\n## steps\n%s\n"%(clean(rec.get("name")),clean(rec.get("recipeYield")),clean(rec.get("totalTime")),
                "\n".join(clean(i) for i in ([ing] if isinstance(ing,str) else ing)),"\n".join(clean(s) for s in steps(rec.get("recipeInstructions"))))
            (raw/f"{id}.recipe.txt").write_text(head)
        (raw/f"{id}.txt").write_text(text)
        print(f"{id:18} ok structured={bool(rec)} chars={len(text)}")
main(Path(sys.argv[1]))
