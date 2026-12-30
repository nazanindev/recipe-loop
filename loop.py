"""The after-cooking loop. Versions live in data/<dish>/history.json.
  loop.py save    data/<dish> '<json from "Copy for Claude">'      start over at v1 (refuses if there is a history)
  loop.py propose data/<dish> '{"feedback":"..","changes":[{"set":"dial:pull","to":120,"why":".."}]}'
  loop.py accept  data/<dish>      turn the proposal into the next version
  loop.py log     data/<dish>
"set" is pick:<fork>, dial:<name>, amount:<ingredient> (as a multiplier, 0.5 to 2), extra:<name> (true/false) or note ("to" is the text).
At most two changes a round, so the next cook can tell what did what. Support is counted here, never taken from the model."""
import copy, datetime, json, statistics, subprocess, sys
from pathlib import Path

def die(m): sys.exit("REFUSED: "+m)
cmd,d=sys.argv[1],Path(sys.argv[2])
F=json.loads((d/"def.json").read_text()); D=json.loads((d/"dish.json").read_text()); R=D["recipes"]; T=D["typical"]
forks={f["k"]:f for f in F["forks"]}; dials={x["k"]:x for x in F.get("dials",[])}; items={i["k"]:i for i in F["show"] if "k" in i}
picks={x:l for g in F.get("picks",[]) for x,l in g["o"].items()}; hasx=lambda r,x: x in r["x"] or x in r["q"]
extras={x for r in R for x in r["x"]}|{x for x in picks if any(hasx(r,x) for r in R)}
hp,pp=d/"history.json",d/"proposal.json"; H=json.loads(hp.read_text()) if hp.exists() else []
of=lambda n,m,w: f"{n} of {m} recipes {w}"

# same rules as the page: with a restriction on, or a meatless version picked, only recipes like that count
sys.path.insert(0,str(Path(__file__).parent)); import restrict
MINE=restrict.mine(); BANS=restrict.bans(MINE); restrict.ready(F,D,MINE)
fits=lambda r: restrict.fits(r,BANS)
breaks=lambda k,o: bool(set(BANS)&set(F.get("has",{}).get(k,{}).get(o,[])))
side=lambda r,k:r["c"].get(k,{}).get("o")
def alike(s):
    p=F.get("pool"); ap=p and s["p"][p["k"]] in p["apart"]
    return [r for r in R if fits(r) and (not p or (side(r,p["k"]) in p["apart"])==ap)],bool(MINE or ap)
def middle(s,k,b):
    rs,live=alike(s); o=b and s["p"][b]; rs=[r for r in rs if "per" in r["q"].get(k,{}) and r["id"] not in D["off"]]
    if live:
        g=F.get("predict",[None])[0]
        for a in([r for r in rs if s.get("g")==r["lang"] and (not g or side(r,g)==s["p"][g])] if s.get("g") else [],[r for r in rs if b and side(r,b)==o]):
            if len(a)>1: rs=a; break
        if rs: return statistics.median(r["q"][k]["per"] for r in rs)
    return (T.get(f"{k}~{s.get('g')}") or T.get(f"{k}@{o}") or T[k])["mid"]

def check(s):
    for k,o in [*s.get("p",{}).items(),*(("x",x) for x in s["x"])]:
        if breaks(k,o): die(f"{o} doesn't fit your restrictions: {', '.join(MINE)}")
    if "pans" in F["base"] and s.get("pan") not in F["base"]["pans"]: die("unknown pan")
    if "size" in F and not F["size"]["min"]<=s.get("size",0)<=F["size"]["max"]: die("size out of range")
    for k,f in forks.items():
        if s.get("p",{}).get(k) not in f["o"]: die(f"{k} has no valid choice")
    for k,x in dials.items():
        if s["dials"].get(k) is not None and not x["min"]<=s["dials"][k]<=x["max"]: die(f"{k} out of range")
    if set(s["x"])-extras: die("unknown extra")
    return {k:s[k] for k in("pan" if "pans" in F["base"] else "grams","p","x","dials","amounts","notes")+(("size",) if "size" in F else ())+(("g",) if s.get("g") else ())}

def apply(s,c):
    fit=[r for r in R if fits(r)]; like=alike(s)[0]
    kind,_,k=c["set"].partition(":"); to=c["to"]
    if not c.get("why","").strip(): die("every change needs a why")
    if kind=="pick":
        if k not in forks or to not in forks[k]["o"]: die(f"no such choice: {k} {to}")
        was=s["p"][k]
        if was==to: die(f"{k} is already {to}")
        s["p"][k]=to; o=forks[k]["o"]
        if k in F.get("predict",[]): s.pop("g",None)
        known=[r for r in fit if r["c"].get(k,{}).get("o") in o]
        return forks[k]["label"],o[was],o[to],of(sum(r["c"][k]["o"]==to for r in known),len(known),"that take a side do this")
    if kind=="dial":
        if k not in dials or not dials[k]["min"]<=to<=dials[k]["max"]: die(f"bad dial: {k} {to}")
        was=s["dials"][k]
        if was==to: die(f"{k} is already {to}")
        s["dials"][k]=to; z=s["size"] if "per" in dials[k] else 1; v=[r["q"][k]["v"]*z for r in like if r["q"].get(k,{}).get("v") is not None]; low=was is not None and to<was
        u=dials[k]["unit"]
        return dials[k]["label"],"not given" if was is None else f"{was} {u}",f"{to} {u}",of(sum(x<=to if low else x>=to for x in v),len(v),"with a number go this "+("low" if low else "high")+" or further")
    if kind=="amount":
        if k not in items or not 0.5<=to<=2 or to==1: die(f"bad amount: {k} x{to}")
        b=items[k].get("by"); o=b and s["p"][b]; was=s["amounts"].get(k,middle(s,k,b)); new=round(was*to,2); s["amounts"][k]=new; v=[r["q"][k]["per"] for r in like if "per" in r["q"].get(k,{}) and r["id"] not in D["off"] and (not b or r["c"].get(b,{}).get("o")==o)]
        return items[k]["name"].capitalize(),"1x",f"{to}x",of(sum(x<=new if to<1 else x>=new for x in v),len(v),"use this "+("little" if to<1 else "much")+" or "+("less" if to<1 else "more"))
    if kind=="extra":
        if k not in extras or (k in s["x"])==bool(to): die(f"bad extra: {k}")
        s["x"]=sorted(set(s["x"])^{k}); return picks.get(k,k.capitalize()),"no" if to else "yes","yes" if to else "no",of(sum(hasx(r,k) for r in fit),len(fit),"do this")
    if kind=="note":
        if not str(to).strip(): die("empty note")
        s["notes"].append(str(to)); return "Note","none",str(to),"Not from the recipes."
    die("unknown change "+c["set"])

def write(H):
    hp.write_text(json.dumps(H,ensure_ascii=False,indent=1)); subprocess.run([sys.executable,"-I",str(Path(__file__).parent/"build.py"),str(d)],check=True)
def show(v):
    for c in v["changes"]: print(f"  {c['label']}: {c['was']} -> {c['now']}\n    why: {c['why']}\n    {c['support']}")
today=datetime.date.today().isoformat()

if cmd=="save":
    if H: die("this dish already has versions; propose a change instead")
    write([dict(date=today,recipe=check(json.loads(sys.argv[3])),feedback="",changes=[])]); print("saved v1")
elif cmd=="propose":
    if not H: die("save a v1 first")
    P=json.loads(sys.argv[3]); cs=P["changes"]
    if not P.get("feedback","").strip(): die("no feedback")
    if not 1<=len(cs)<=2: die("one or two changes a round")
    if len({c["set"] for c in cs if c["set"]!="note"})+sum(c["set"]=="note" for c in cs)!=len(cs): die("same thing changed twice")
    s=copy.deepcopy(H[-1]["recipe"]); out=[]
    for c in cs:
        l,was,now,sup=apply(s,c); out.append(dict(set=c["set"],label=l,was=was,now=now,why=c["why"],support=sup))
    v=dict(date=today,base=len(H),recipe=check(s),feedback=P["feedback"],changes=out); pp.write_text(json.dumps(v,ensure_ascii=False,indent=1)); print(f"proposed v{len(H)+1}, not saved yet"); show(v)
elif cmd=="accept":
    if not pp.exists(): die("nothing proposed")
    v=json.loads(pp.read_text())
    if v.pop("base")!=len(H): die("proposal is for an older version")
    write(H+[v]); pp.unlink(); print(f"saved v{len(H)+1}")
elif cmd=="log":
    for i,v in enumerate(H): print(f"v{i+1} {v['date']}"+(f"  \"{v['feedback']}\"" if v["feedback"] else "")); show(v)
else: die("unknown command")
