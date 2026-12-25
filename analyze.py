"""Check every quote against its page, normalise quantities, count the forks, write dish.json.
usage: python3 -I analyze.py data/<dish>      exits 1 if any quote is not on its page
Everything dish-specific lives in def.json: kinds (how each ingredient is measured), weights, derive rules."""
import html, json, re, statistics as st, sys
from collections import Counter, defaultdict
from pathlib import Path

MASS={"g":1,"lb":453.6,"oz":28.35}; VOL={"l":1000,"qt":946,"cup":240}; SPOON={"tsp":1,"tbsp":3,"cup":48}
UNIT={"min":"minutes","h":"hours","F":"°F","in":"inches"}
sq=lambda s: re.sub(r"\s+"," ",html.unescape(s)).strip()

def norm(D,k,a,u):
    if a=="-": return None
    own=D["weights"].get(k,{})
    table={"mass":MASS,"vol":VOL,"spoon":SPOON,"count":{"each":1},"dial":{}}[D["kinds"][k]]
    if u in own: return float(a)*own[u]
    if u in table: return float(a)*table[u]
    if D["kinds"][k]=="dial":                      # a time or temperature has to be in the unit its dial shows
        want={x["k"]:x["unit"] for x in D.get("dials",[])}.get(k)
        if want is None or UNIT.get(u,u)==want: return float(a)
        sys.exit(f"{k} is in {u}, but its dial is in {want}")
    sys.exit(f"no weight for {k} in {u}")

def load(d,D):
    rs=[]; bad=[]; cache={}
    urls=dict(l.split(None,1) for l in (d/"urls.txt").read_text().splitlines() if l and l[0]!="#")
    def page(p):
        if p not in cache: cache[p]=" ".join(sq((d/"raw"/f).read_text()) for f in(p+".txt",p+".recipe.txt") if (d/"raw"/f).exists())
        return cache[p]
    for l in (d/"recipes.txt").read_text().splitlines():
        if not l.strip() or l[0]=="#": continue
        if l[0]=="@":
            id,p,title,by,lang,cp=[x.strip() for x in l[1:].split("|")]
            r=dict(id=id,page=p,url=urls[p].strip(),title=title,by=by,lang=lang,copies=[urls[c].strip() for c in cp.split()],q={},c={},x={}); rs.append(r); continue
        head,quote=[x.strip() for x in l.split("|",1)]
        if not quote or any(sq(x) not in page(r["page"]) for x in quote.split(" … ")): bad.append((r["id"],quote))
        kind,rest=head.split(None,1)
        if kind=="q": k,a,u=rest.split(); r["q"][k]=dict(v=norm(D,k,a,u),quote=quote)
        elif kind=="c": k,o=rest.split(); r["c"][k]=dict(o=o,quote=quote)
        else: r["x"][rest]=quote
    for r,q in((x["id"],x["page"]) for x in rs): D.setdefault("pages",{})[r]=q
    for s in D["steps"] if D.get("traced") else []:    # every step names its source, and so does every number in it
        for p in s["do"]:
            src=p[2] if len(p)>2 else ""
            if not src and (re.search(r"\d",p[0]) or not re.search(r"\{=?\w+\}",p[0])): sys.exit("step with no source: "+p[0])
            if src and src!="guess":
                id,q=src.split(" | ")
                if sq(q) not in page(D["pages"][id]): bad.append(("step, "+id,q))
    return rs,bad

def main(d):
    D=json.loads((d/"def.json").read_text()); rs,bad=load(d,D)
    for b in bad: print("NOT ON PAGE:",*b)
    if bad: sys.exit(1)
    known={f["k"]:set(f["o"])|{"unclear","open","either"} for f in D["forks"]}
    for r in rs:
        for fork,o,need in D["derive"]:            # first rule that fits wins; a hand-read choice beats any rule
            if fork not in r["c"] and all(n in r["q"] for n in need):
                r["c"][fork]=dict(o=o,quote=" · ".join(dict.fromkeys(r["q"][n]["quote"] for n in need)))
        for k,c in r["c"].items():
            if c["o"] not in known.get(k,()): sys.exit(f"{r['id']}: unknown choice {k} {c['o']}")
    for x in D.get("dials",[]):                    # a dial that depends on size is kept per unit of size
        for r in rs:
            if "per" in x and x["k"] in r["q"]:
                q,z=r["q"][x["k"]],r["q"].get(x["per"])
                if z: q["v"]=round(q["v"]/z["v"],3); q["quote"]+=" · "+z["quote"]
                else: q["v"]=None
    B=D["base"]; ratios=defaultdict(list)
    for r in rs:
        m=r["q"].get(B["k"],{}).get("v")
        for k,x in r["q"].items():
            if k==B["k"] or x["v"] is None: continue
            if D["kinds"][k]=="dial": ratios[k].append((x["v"],r["id"]))
            elif m: x["per"]=round(x["v"]*B["per"]/m,2); ratios[k].append((x["per"],r["id"]))
    flags=[]
    for k,v in ratios.items():
        med=st.median(a for a,_ in v)
        flags+=[(r,k,a,round(med,1)) for a,r in v if len(v)>5 and (a>med*5 or a<med/5)]
    off={r for r,n in Counter(f[0] for f in flags).items() if n>=3}   # odd on 3+ ingredients = the base weight is the odd one
    typical={}
    for k,v in ratios.items():
        a=sorted(x for x,r in v if r not in off or D["kinds"][k]=="dial")
        qs=st.quantiles(a,n=4) if len(a)>3 else [a[0],st.median(a),a[-1]]
        typical[k]=dict(low=round(qs[0],2),mid=round(st.median(a),2),high=round(qs[2],2),n=len(a))
    for i in D["show"]:                            # an amount can depend on a choice: butter in an all-butter crust, say
        if "by" in i:
            for o in sorted({r["c"].get(i["by"],{}).get("o") for r in rs}-{None}):
                a=sorted(r["q"][i["k"]]["per"] for r in rs if r["c"].get(i["by"],{}).get("o")==o and "per" in r["q"].get(i["k"],{}) and r["id"] not in off)
                if a:
                    qs=st.quantiles(a,n=4) if len(a)>3 else [a[0],0,a[-1]]
                    typical[f"{i['k']}@{o}"]=dict(low=round(qs[0],2),mid=round(st.median(a),2),high=round(qs[2],2),n=len(a))
    print(len(rs),"recipes,",sum(len(r["q"])+len(r["x"]) for r in rs)+sum(1 for r in rs for c in r["c"].values() if c["quote"]),"values, every quote found on its page")
    for f in flags: print("ODD QUANTITY: %s %s = %s, median %s"%f)
    print("left out of medians:",sorted(off))
    for f in D["forks"]:
        for lang in D["langs"]: print(f"{f['k']:9} {lang}",dict(Counter(r["c"].get(f["k"],{"o":"unclear"})["o"] for r in rs if r["lang"]==lang)))
    print("extras",Counter(x for r in rs for x in r["x"]).most_common()); print(json.dumps(typical))
    (d/"dish.json").write_text(json.dumps(dict(recipes=rs,typical=typical,flags=flags,off=sorted(off)),ensure_ascii=False,indent=1))
main(Path(sys.argv[1]))
