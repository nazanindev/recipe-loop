"""usage: python3 -I check.py data/<dish>   opens the built page in headless Chrome, clicks every dot, tries 1,000
random sets of choices, and prints the default recipe. Does the same for each restriction the dish is tagged for. Lists any fresh ingredient
the Prep steps never mention. Exits 1 if anything breaks, 2 if Chrome isn't installed."""
import html, json, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent)); import build, restrict
T=r'''<script>const E=[];addEventListener("error",e=>E.push(e.message));let sd=3;const rn=n=>(sd=(sd*1103515245+12345)%2147483648)%n;
const text=()=>$("#pot").innerText,first=text();if(!first.trim()||!document.querySelector(".dot"))E.push("the page crashed while loading, so it is blank or half empty");
const bad=()=>{for(const l of document.querySelectorAll("#pot ol li")){const c=l.cloneNode(true);c.querySelectorAll("small").forEach(x=>x.remove());const t=c.textContent;if(/undefined|NaN|null|[{}]|\.\.|,,| ,|  |^[a-z,. ]/.test(t))E.push("step reads wrong: "+t)}
 if(/undefined|NaN|[{}]/.test($("#pot").textContent))E.push("bad amount with "+JSON.stringify(S.p))};bad();
for(const[k,r]of[...document.querySelectorAll(".dot")].map(b=>[b.dataset.k,b.dataset.r])){$(`[data-k="${k}"][data-r="${r}"]`).click();if(document.querySelectorAll("#forks .said").length!=1)E.push("dot shows nothing: "+k+" "+r)}
for(const n of [...document.querySelectorAll("[data-n]")].map(b=>b.dataset.n)){$(`[data-n="${n}"]`).click();bad()}
const WORDS={dairy:/\b(butter|buttermilk|milk|cream|cheese|mozzarella|yogurt)\b/i,eggs:/\beggs?\b/i,beef:/\bbeef\b/i,meat:/\b(meat|beef|lamb|goat|chicken|pork|bones)\b/i,gluten:/\b(flour|beer)\b/i,pork:/\b(pork|bacon|lard)\b/i};
delete S.g;for(let i=0;i<(MINE.bans.length?300:1000);i++){for(const f of F.forks){const o=Object.keys(f.o);S.p[f.k]=o[rn(o.length)]}S.x=XT.map(x=>x[0]).filter(()=>rn(3)==0);if(F.base.pans){const p=Object.keys(F.base.pans);S.pan=p[rn(p.length)]}pot();bad();
 if(MINE.bans.length){const c=$("#pot").cloneNode(true);c.querySelectorAll("small,.np").forEach(e=>e.remove());const t=c.textContent.replace(/(plant|vegan|coconut|vegetable) (melting )?\w+|(isn't|without|no) \w+/gi,"");for(const b of MINE.bans)if(WORDS[b]?.test(t))E.push(`the recipe still has ${t.match(WORDS[b])[0]}`)}}
document.body.innerHTML="<pre id=res></pre>";$("#res").textContent=JSON.stringify([...new Set(E)].slice(0,8))+"\n"+first</script>'''
names=["google-chrome","google-chrome-stable","chromium","chromium-browser","chrome"]
mac="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
chrome=mac if Path(mac).exists() else next((p for n in names if (p:=shutil.which(n))),None)
if not chrome: print("Chrome not found. Open the page and look at it instead."); sys.exit(2)
d=Path(sys.argv[1]); mine=restrict.mine(); F=json.loads((d/"def.json").read_text())
runs=[[],*[[x if x in restrict.RULES else "no "+x] for x in F.get("diets",[])]]
if mine and mine not in runs: runs.append(mine)
def run(names):
    page=build.page(d,names=names)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
        f=Path(t)/"t.html"; f.write_text(page+T)
        out=subprocess.run([chrome,"--headless=new","--disable-gpu",f"--user-data-dir={t}/p","--dump-dom",f.as_uri()],capture_output=True,text=True,timeout=90).stdout
    m=re.search(r'<pre id="res">(.*?)</pre>',out,re.S)
    if not m: return ["the page's own script crashed, so it would show up blank or half empty"],""
    errs,_,recipe=html.unescape(m[1]).partition("\n"); return json.loads(errs),recipe
# fresh things you'd have to cut that no Prep step mentions. Only a warning: some go in whole, and sprigs and bay leaves are skipped
CUT=r"onion|shallot|scallion|leek|garlic|ginger|carrot|celery|parsnip|potato|turnip|radish|cabbage|mushroom|pepper(?!corn)s?(?= *$|,)|chile|tomato|cucumber|zucchini|eggplant|squash|apple|pear|orange|lemon|lime|parsley|cilantro|basil|mint|dill|bacon|sausage|rib|beef|pork|lamb|chicken|duck|steak"
SKIP=r"sprig|canned|dried|ground|powder|paste|sauce|stock|broth|juice|vinegar|oil|flakes|black pepper|white pepper|mashed|frozen|bouillon|\bfat$|tied together"
def unprepped(F):
    words={**F.get("lists",{}),**F.get("words",{})}
    def full(t,n=0): return re.sub(r"\{(\w+)\}",lambda m:" ".join(full(i[0],n+1) for i in words.get(m[1],[])) if n<4 else "",t)
    prep=" ".join(full(p[0]) for s in F["steps"] if isinstance(s,dict) and s.get("part")=="Prep" for p in s["do"]).lower()
    label=F["base"]["label"]; names=[i["name"] for i in F["show"]]+([p[0] for p in label] if isinstance(label,list) and not F["base"].get("pans") else [])
    return [n for n in dict.fromkeys(names) if not re.search(SKIP,n.lower()) and (m:=re.search(rf"\b({CUT})",n.lower())) and m[1] not in prep]
with ThreadPoolExecutor(3) as p: res=list(p.map(run,runs))
print(res[runs.index(mine)][1]); bad=[f"{', '.join(n) or 'no restrictions'}: {e}" for n,(es,_) in zip(runs,res) for e in es]
for n in unprepped(F): print("NO PREP STEP:",n)
print("\nproblems:","\n".join(bad) or "none"); sys.exit(bool(bad))
