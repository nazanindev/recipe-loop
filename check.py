"""usage: python3 -I check.py data/<dish>   opens the built page in headless Chrome, clicks every dot, tries 1,000
random sets of choices, and prints the default recipe. Exits 1 if anything breaks, 2 if Chrome isn't installed."""
import html, re, shutil, subprocess, sys, tempfile
from pathlib import Path
T='''<script>const E=[];addEventListener("error",e=>E.push(e.message));let sd=3;const rn=n=>(sd=(sd*1103515245+12345)%2147483648)%n;
const text=()=>$("#pot").innerText,first=text();if(!first.trim()||!document.querySelector(".dot"))E.push("the page crashed while loading, so it is blank or half empty");
const bad=()=>{for(const l of document.querySelectorAll("#pot ol li")){const c=l.cloneNode(true);c.querySelectorAll("small").forEach(x=>x.remove());const t=c.textContent;if(/undefined|NaN|null|[{}]|\\.\\.|,,| ,|  |^[a-z,. ]/.test(t))E.push("step reads wrong: "+t)}
 if(/undefined|NaN|[{}]/.test($("#pot").textContent))E.push("bad amount with "+JSON.stringify(S.p))};bad();
for(const[k,r]of[...document.querySelectorAll(".dot")].map(b=>[b.dataset.k,b.dataset.r])){$(`[data-k="${k}"][data-r="${r}"]`).click();if(document.querySelectorAll("#forks .said").length!=1)E.push("dot shows nothing: "+k+" "+r)}
for(let i=0;i<1000;i++){for(const f of F.forks){const o=Object.keys(f.o);S.p[f.k]=o[rn(o.length)]}S.x=XT.map(x=>x[0]).filter(()=>rn(3)==0);if(F.base.pans){const p=Object.keys(F.base.pans);S.pan=p[rn(p.length)]}pot();bad()}
document.body.innerHTML="<pre id=res></pre>";$("#res").textContent=JSON.stringify([...new Set(E)].slice(0,8))+"\\n"+first</script>'''
names=["google-chrome","google-chrome-stable","chromium","chromium-browser","chrome"]
mac="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
chrome=mac if Path(mac).exists() else next((p for n in names if (p:=shutil.which(n))),None)
if not chrome: print("Chrome not found. Open the page and look at it instead."); sys.exit(2)
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
    f=Path(t)/"t.html"; f.write_text((Path(sys.argv[1])/"index.html").read_text()+T)
    out=subprocess.run([chrome,"--headless=new","--disable-gpu",f"--user-data-dir={t}/p","--dump-dom",f.as_uri()],capture_output=True,text=True,timeout=90).stdout
m=re.search(r'<pre id="res">(.*?)</pre>',out,re.S)
if not m: print("The page's own script crashed, so it would show up blank or half empty."); sys.exit(1)
errs,_,recipe=html.unescape(m[1]).partition("\n"); print(recipe); print("\nproblems:",errs if errs!="[]" else "none"); sys.exit(errs!="[]")
