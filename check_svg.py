"""Check a local single-view SVG against approved text and part rectangles."""
import argparse
from collections import Counter
from hashlib import sha256
import itertools
import json
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET

DISCLAIMER = "Drafting aid only. This is not legal advice, not a patentability or filing opinion, and not a substitute for review by a registered patent practitioner. A passing check does not mean a drawing meets USPTO requirements."
NS = "{http://www.w3.org/2000/svg}"
REVIEW = "HUMAN_REVIEW"


def digest(blob):
    return sha256(blob).hexdigest()


def numbers(values, size):
    coords = tuple(map(float, values))
    if len(coords) != size or not all(map(math.isfinite, coords)):
        raise ValueError("Invalid coordinates")
    return coords


def verify(spec, mapping, svg):
    findings, checked = [], []
    report = dict(schema="figure-check-v0.1", disclaimer=DISCLAIMER,
                  spec_sha256=digest(spec), svg_sha256=digest(svg),
                  findings=findings, checks=checked)

    def issue(code, severity=REVIEW, **data):
        findings.append(dict(code=code, severity=severity, **data))

    try:
        inspect(spec, mapping, svg, issue, checked)
    except (ET.ParseError, ValueError, KeyError, TypeError, AttributeError, OverflowError) as exc:
        issue("INVALID_INPUT", detail=str(exc))
    report["status"] = (REVIEW if any(f["severity"] == REVIEW for f in findings)
                        else "FAIL" if findings else "PASS")
    return report


def inspect(spec, mapping, svg, issue, checked):
    text = spec.decode("utf-8")
    if mapping["schema"] != "parts-mapping-v0.1" or (
            mapping["offset_unit"], mapping["offset_base"], mapping["end"]
            ) != ("utf-8-bytes", 0, "exclusive"):
        raise ValueError("Unsupported mapping")
    if digest(spec) != mapping["spec_sha256"]:
        issue("SOURCE_CHANGED")
    if re.search(r"\d+\s*(?:[-–—]|to)\s*\d+", text):
        issue("AMBIGUOUS_RANGE")
    parts, boxes = {}, {}
    for p in mapping["parts"]:
        n, name = p["numeral"], p["part_id"]
        if not re.fullmatch(r"[0-9]+[a-z]?", n) or n in parts or not name or name in boxes:
            raise ValueError("Invalid or repeated part ID or numeral")
        a, b = p["span_start"], p["span_end"]
        if not (0 <= a < b <= len(spec) and spec[a:b] == n.encode()
                and digest(spec[a:b]) == p["sha256"]
                and not re.search(r"\w$", spec[:a].decode())
                and not re.match(r"\w", spec[b:].decode())):
            issue("SPAN_MISMATCH", numeral=n, span=[a,b])
        x,y,u,v = numbers(p["rect"], 4)
        if x >= u or y >= v:
            raise ValueError("Degenerate rectangle")
        parts[n] = p
        boxes[name] = (x,y,u,v)
    if not parts:
        raise ValueError("Empty mapping")
    prose = re.sub(r"\bFIG(?:URE)?\.?\s*\d+[a-z]?\b", "", text, flags=re.I)
    for token in sorted(set(re.findall(r"\b\d+[a-z]?\b", prose)) - parts.keys()):
        issue("UNMAPPED_SOURCE_TOKEN", numeral=token)
    for i,j in itertools.combinations(boxes, 2):
        a,b,c,d = boxes[i]
        e,f,g,h = boxes[j]
        if max(a,e) < min(c,g) and max(b,f) < min(d,h):
            issue("OVERLAP", parts=[i,j])
    if len(svg) > 2000000 or b"\x00" in svg or "<!" in svg.decode("utf-8") or b"xml-stylesheet" in svg:
        raise ValueError("Unsupported SVG declarations or size")
    root = ET.fromstring(svg)
    if root.tag != NS+"svg":
        raise ValueError("Expected SVG namespace")
    left, top, width, height = numbers(root.attrib["viewBox"].split(), 4)
    def inside(x,y):
        return left < x < left+width and top < y < top+height

    allowed = {"svg":"viewBox", "defs":"", "marker":"id markerWidth markerHeight refX refY markerUnits",
               "circle":"cx cy r fill", "rect":"id x y width height fill stroke stroke-width",
               "g":"id", "text":"id x y font-size font-family text-anchor",
               "line":"id x1 y1 x2 y2 stroke stroke-width marker-end"}
    for node in root.iter():
        tag = node.tag.removeprefix(NS)
        if node.tag != NS+tag or tag not in allowed or set(node.attrib)-set(allowed[tag].split()):
            issue("UNSUPPORTED_SVG", element=tag)
            return
    if any(e.tag not in (NS+"rect",NS+"g",NS+"defs") for e in root):
        issue("UNPAIRED_ELEMENT")
    defs = root.findall(NS+"defs")
    if len(defs)!=1 or len(defs[0])!=1:
        issue("MARKER_COUNT")
    ids = [el.get("id") for el in root.iter() if el.get("id") is not None]
    if len(set(ids)) != len(ids):
        issue("REPEATED_ID")
    markers = root.findall(NS+"defs/"+NS+"marker")
    if len(markers)!=1 or markers[0].attrib != dict(id="tip",markerWidth="6",markerHeight="6",refX="3",refY="3",markerUnits="userSpaceOnUse") or (
            markers[0].get("refX"), markers[0].get("refY")) != ("3","3") or (
            len(markers[0])!=1 or markers[0][0].tag!=NS+"circle" or
            markers[0][0].attrib != dict(cx="3",cy="3",r="1.8",fill="black")):
        issue("AMBIGUOUS_MARKER")
    drawn = {}
    for el in root.findall(NS+"rect"):
        name = el.get("id")
        x,y,w,h = numbers([el.get(k) for k in ("x","y","width","height")],4)
        actual = (x,y,x+w,y+h)
        if (name in drawn or actual != boxes.get(name) or not inside(x,y)
            or not inside(x+w,y+h) or el.get("stroke")!="black" or el.get("fill")!="none"
            or el.get("stroke-width")!="0.8" or len(el)):
            issue("RECT_MISMATCH", part_id=name, actual_rect=actual)
        drawn[name] = actual
    if boxes.keys() != drawn.keys():
        issue("RECT_SET_CHANGED")
    pairs, labels = [], []
    for group in root.findall(NS+"g"):
        if sorted(el.tag for el in group) != [NS+"line",NS+"text"] or any(len(e) for e in group):
            issue("UNCLEAR_PAIR")
            continue
        label, line = group.find(NS+"text"), group.find(NS+"line")
        n = (label.text or "").strip()
        x,y = numbers([label.get("x"),label.get("y")],2)
        a,b,u,v = numbers([line.get(k) for k in ("x1","y1","x2","y2")],4)
        if (not inside(x,y) or not inside(a,b) or not inside(u,v) or (a,b)==(u,v)
            or abs(a-x)>1 or not 0 < b-y <= 4 or label.get("font-size")!="9"
            or label.get("font-family")!="sans-serif" or label.get("text-anchor")!="middle" or line.get("stroke")!="black"
            or line.get("stroke-width")!="0.65" or line.get("marker-end")!="url(#tip)"):
            issue("UNCLEAR_PAIR", numeral=n)
        labels.append((x,y,n))
        pairs.append((n,u,v))
    for x,y,n in labels:
        if not (inside(x-2.6*len(n),y-9) and inside(x+2.6*len(n),y+1)):
            issue("CLIPPED_LABEL",numeral=n)
    for (x,y,n),(u,v,m) in itertools.combinations(labels,2):
        if abs(x-u)<2.5*(len(n)+len(m)) and abs(y-v)<10:
            issue("LABEL_COLLISION",numerals=[n,m])
    counts = Counter(n for n,_,_ in pairs)
    for n in sorted(parts.keys() | counts.keys()):
        if n not in parts:
            issue("UNMAPPED_LABEL","FAIL",numeral=n)
        elif counts[n]!=1:
            issue("MISSING_LABEL" if not counts[n] else "DUPLICATE_LABEL",
                  "FAIL",numeral=n,count=counts[n],expected_rect=parts[n]["rect"],
                  span=[parts[n]["span_start"],parts[n]["span_end"]])
    for n,x,y in pairs:
        if n not in parts or counts[n]!=1:
            continue
        p = parts[n]
        hits = [key for key,(a,b,c,d) in drawn.items() if a<x<c and b<y<d]
        edge = any(a<=x<=c and b<=y<=d and (x in (a,c) or y in (b,d))
                   for a,b,c,d in drawn.values())
        row = dict(numeral=n, span=[p["span_start"],p["span_end"]], expected_part=p["part_id"],
                   expected_rect=p["rect"], tip=[x,y],
                   actual_hit="EDGE" if edge else hits[0] if len(hits)==1 else hits or "NONE")
        checked.append(row)
        if edge or len(hits)>1:
            issue("AMBIGUOUS_TIP",**row)
        elif any(abs(x-u)<=3*len(t) and v-9<=y<=v+1 for u,v,t in labels):
            issue("TIP_ON_TEXT",**row)
        elif hits != [p["part_id"]]:
            issue("WRONG_TARGET" if hits else "NO_TARGET","FAIL",**row)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for key, default in [("spec","spec.txt"),("parts","parts.json"),("svg","diagram.svg")]:
        cli.add_argument("--"+key,type=Path,default=Path(default))
    cli.add_argument("-o",type=Path,default=Path("report.json"))
    args = cli.parse_args()
    if args.o.resolve() in {p.resolve() for p in (args.spec,args.parts,args.svg)}:
        cli.error("Use a separate report file")
    try:
        raw = args.parts.read_bytes()
        result = verify(args.spec.read_bytes(),json.loads(raw),args.svg.read_bytes())
        result["mapping_sha256"] = digest(raw)
    except (OSError,ValueError) as exc:
        result = dict(schema="figure-check-v0.1",status=REVIEW, disclaimer=DISCLAIMER,
                      checks=[],findings=[dict(code="INPUT_ERROR",severity=REVIEW,detail=str(exc))])
    args.o.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    print(result["status"],args.o)
    return {"PASS":0,"FAIL":1,REVIEW:2}[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
