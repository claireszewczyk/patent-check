"""Rebuild the standalone comparison from the bundled synthetic example."""
from pathlib import Path
import json
import xml.etree.ElementTree as ET
from generate_svg import generate
from check_svg import NS, verify, DISCLAIMER

ET.register_namespace("",NS[1:-1])
spec = Path("spec.txt").read_bytes()
parts = json.loads(Path("parts.json").read_bytes())
original = generate(spec,parts)
root = ET.fromstring(original)
for g in root.findall(NS+"g"):
    label = g.find(NS+"text").text
    if label in ("70","71"):
        g.find(NS+"line").set("x2","155" if label=="70" else "55")
swapped = ET.tostring(root,encoding="utf-8")
Path("swapped.svg").write_bytes(swapped)
result = verify(spec,parts,swapped)
assert verify(spec,parts,original)["status"]=="PASS"
assert [e["code"] for e in result["findings"]]==["WRONG_TARGET"]*2
Path("swapped-report.json").write_text(json.dumps(result,indent=2)+"\n")
def preview(blob,bad):
    tree=ET.fromstring(blob)
    for g in tree.findall(NS+"g"):
        if g.find(NS+"text").text in ("70","71"):
            color="#b44023" if bad else "#007466"
            g.find(NS+"line").set("stroke",color)
            g.find(NS+"line").set("stroke-width","1.4")
            g.find(NS+"text").set("fill",color)
            g.find(NS+"text").set("font-weight","bold")
    return ET.tostring(tree,encoding="unicode")
page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Figure review • Synthetic cartridge</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1080px;padding:4vw;color:#192b32;background:#f4f4ee;font:17px/1.48 system-ui}
header{border-bottom:1px solid #abb6b4;padding-bottom:12px;display:flex;justify-content:space-between;gap:12px}
header,b{font:700 12px/1.45 ui-monospace,monospace;letter-spacing:.09em;text-transform:uppercase}
h1{font:normal clamp(32px,5vw,55px)/1.1 Georgia;margin:34px 0 12px}p{margin:0 0 20px}
main{background:white;border:1px solid #d3d9d7;padding:clamp(14px,3vw,32px);border-radius:12px}
input{accent-color:#176055}label{cursor:pointer;padding:9px 12px 9px 0;display:inline-block}
section{display:none}#bad:checked~.bad,#good:checked~.good{display:block}
svg{width:100%;display:block;max-height:380px;margin:20px auto}
aside{background:#e5f4ee;color:#075947;padding:16px;border-radius:6px}.bad aside{background:#fff1e8;color:#903318}
footer{font-size:13px;color:#4b5b5f;margin:20px 0}mark{background:#ffebbd}a{color:inherit}
</style><header><span>Figure review / 01</span><span>Offline prototype · v0.1</span></header>
<h1>Same numbers, different targets</h1>
<p>Follow the two colored lines. The specification says “Quick connects <mark>70 and 71</mark> join tubing 73 and 75.” The approved map puts 70 on the left and 71 beside it.</p>
<main><input type="radio" name="view" id="bad" checked><label for="bad">Swapped pointers</label>
<input type="radio" name="view" id="good"><label for="good">Original drawing</label>
<section class="bad">"""+preview(swapped,True)+"""<aside><b>Fail · 2 misplaced pointers</b><br>
70 points to connector 71. Its source spans bytes [202, 204).<br>
71 points to connector 70. Its source spans bytes [209, 211).</aside></section>
<section class="good">"""+preview(original,False)+"""<aside><b>Pass · 8 of 8 matched</b><br>Each label points inside its approved rectangle. Both connectors match the source map.</aside></section></main>
<footer>Synthetic example. Color highlights are for this comparison only. The checker reads the black-and-white SVG files. This page displays saved results.<br><br>"""+DISCLAIMER+"</footer></html>"
Path("Start Here.html").write_text(page,encoding="utf-8")
