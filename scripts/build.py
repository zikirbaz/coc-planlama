"""site/page.html sablonuna veriyi ve motoru gomup _site/index.html uretir."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
page = open(os.path.join(ROOT, "site", "page.html"), encoding="utf-8").read()
data = open(os.path.join(ROOT, "data", "data.json"), encoding="utf-8").read().strip()
engine = open(os.path.join(ROOT, "site", "engine.js"), encoding="utf-8").read()
engine = engine.replace('if(typeof module!=="undefined")module.exports=makeEngine;', "")
assert "__DATA__" in page and "__ENGINE__" in page
out = os.path.join(ROOT, "_site")
os.makedirs(out, exist_ok=True)
with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
    f.write(page.replace("__DATA__", data).replace("__ENGINE__", engine))
open(os.path.join(out, ".nojekyll"), "w").close()
print("_site/index.html hazir")
