"""Check every quote against its page, normalise quantities, count the forks, write dish.json.
usage: python3 -I analyze.py data/<dish>      exits 1 if any quote is not on its page
Everything dish-specific lives in def.json: kinds (how each ingredient is measured), weights, derive rules."""
import html, json, re, statistics as st, sys
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent)); import restrict

MASS={"g":1,"lb":453.6,"oz":28.35}; VOL={"l":1000,"qt":946,"cup":240}; SPOON={"tsp":1,"tbsp":3,"cup":48}
UNIT={"min":"minutes","h":"hours","F":"°F","in":"inches"}
# words that usually mean an ingredient has something a restriction rules out; only used to catch a missing tag
WORDS={"dairy":r"butter|buttermilk|milk|cream|cheese|yogurt|queso|mozzarella|leche|crema|mantequilla|ghee","eggs":r"eggs?|huevos?","beef":r"beef|chuck|short ribs?|res|brisket",
 "pork":r"pork|bacon|ham|lard|cerdo|puerco|manteca|chorizo|tocino","meat":r"lamb|goat|chicken|turkey|duck|chivo|cordero|borrego|pollo|gelatin","fish":r"fish|shrimp|anchov\w+|pescado|worcestershire",
 "gluten":r"flour|beer|cerveza|soy sauce|maggi|ramen|breadcrumbs|harina|pasta","honey":r"honey|miel"}
NOT=r"(vegan|plant|soy|almond|oat|coconut|non-?dairy|dairy-free|vegetable|no|peanut|nut|cocoa|corn|other vegan)[- ](based )?\w+|cream of \w+|creamy|butternut|corn (or|and) flour"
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
            r=dict(id=id,page=p,url=urls[p].strip(),title=title,by=by,lang=lang,copies=[urls[c].strip() for c in cp.split()],q={},c={},x={},**({"h":{}} if "diets" in D else {})); rs.append(r); continue
        head,quote=[x.strip() for x in l.split("|",1)]
        if head=="has nothing": r["checked"]=True; continue
        if not quote or any(sq(x) not in page(r["page"]) for x in quote.split(" … ")): bad.append((r["id"],quote))
        kind,rest=head.split(None,1)
        if kind=="q": k,a,u=rest.split(); r["q"][k]=dict(v=norm(D,k,a,u),quote=quote)
        elif kind=="c": k,o=rest.split(); r["c"][k]=dict(o=o,quote=quote)
        elif kind in("has","side"): r["h"][rest]=dict(w=kind,quote=quote)   # side = only in a part you can leave off or swap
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
    if "diets" in D:
        use=set(restrict.bans([x if x in restrict.RULES else "no "+x for x in D["diets"]]))
    if "diets" in D:                               # every recipe has to be tagged, and anything that looks missed is printed
        for r in rs:
            if not r["h"] and not r.pop("checked",0): sys.exit(f"{r['id']} has no 'has' line. Write 'has nothing |' if it has none of these: "+", ".join(WORDS))
            f=d/"raw"/(r["page"]+".recipe.txt")
            if not f.exists(): print("NO INGREDIENT LIST, tags read by hand:",r["id"]); continue
            for l in f.read_text().split("## ingredients")[-1].split("## steps")[0].splitlines():
                for t,w in WORDS.items():
                    if t not in use: continue
                    if t not in r["h"] and re.search(rf"\b({w})\b",re.sub(NOT," ",l,flags=re.I),re.I): print(f"CHECK {r['id']}: is this {t}? {l[:90]}")
    known={f["k"]:set(f["o"])|{"unclear","open","either"} for f in D["forks"]}
    if "names" in D: known["name"]=set(D["names"])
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
    B=D["base"]; ratios=defaultdict(list); every=rs
    apart=lambda r: "pool" in D and r["c"].get(D["pool"]["k"],{}).get("o") in D["pool"]["apart"]   # a meatless version's amounts stay out of the meat ones
    rs=[r for r in every if not apart(r)]
    for r in every:
        m=r["q"].get(B["k"],{}).get("v")
        for k,x in r["q"].items():
            if k==B["k"] or x["v"] is None: continue
            if D["kinds"][k]=="dial":
                if not apart(r) or k in D["pool"]["dials"]: ratios[k].append((x["v"],r["id"]))
            elif m:
                x["per"]=round(x["v"]*B["per"]/m,2)
                if not apart(r): ratios[k].append((x["per"],r["id"]))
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
    if "names" in D:                               # each group of names gets its own amounts, from its recipes that agree on the main split
        main_=D["predict"][0]; pick=lambda r: r["c"].get(main_,{}).get("o")
        for g in D["langs"]:
            mine=[r for r in rs if r["lang"]==g and r["id"] not in off]; most=Counter(map(pick,mine)).most_common(1)[0][0]
            for k in sorted({i["k"] for i in D["show"] if "k" in i}):
                a=sorted(r["q"][k]["per"] for r in mine if pick(r)==most and "per" in r["q"].get(k,{}))
                if len(a)>1:
                    qs=st.quantiles(a,n=4) if len(a)>3 else [a[0],0,a[-1]]
                    typical[f"{k}~{g}"]=dict(low=round(qs[0],2),mid=round(st.median(a),2),high=round(qs[2],2),n=len(a))
    rs=every
    print(len(rs),"recipes,",sum(len(r["q"])+len(r["x"]) for r in rs)+sum(1 for r in rs for c in r["c"].values() if c["quote"]),"values, every quote found on its page")
    for f in flags: print("ODD QUANTITY: %s %s = %s, median %s"%f)
    print("left out of medians:",sorted(off))
    for f in D["forks"]:
        for lang in D["langs"]: print(f"{f['k']:9} {lang}",dict(Counter(r["c"].get(f["k"],{"o":"unclear"})["o"] for r in rs if r["lang"]==lang)))
    pk={x for g in D.get("picks",[]) for x in g["o"]}   # rows you switch on one by one: a recipe has one if it lists it as an amount or as an x
    for g in D.get("picks",[]):
        n={x:sum(x in r["x"] or x in r["q"] for r in rs) for x in g["o"]}
        if not all(n.values()): sys.exit("no recipe has: "+", ".join(x for x in n if not n[x]))
        print("pick  ",g["q"],dict(sorted(n.items(),key=lambda a:-a[1])))
    print("extras",Counter(x for r in rs for x in r["x"] if x not in pk).most_common()); print(json.dumps(typical))
    (d/"dish.json").write_text(json.dumps(dict(recipes=rs,typical=typical,flags=flags,off=sorted(off)),ensure_ascii=False,indent=1))
main(Path(sys.argv[1]))
