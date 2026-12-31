"""Single-view drawing generator. No network, packages or external renderer."""
import argparse
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET


def generate(spec, mapping):
    if hashlib.sha256(spec).hexdigest() != mapping["spec_sha256"]:
        raise ValueError("Text changed. Review the approved mapping first.")
    parts = mapping["parts"]
    bounds = [p["rect"] for p in parts]
    left = min(b[0] for b in bounds) - 12
    top = min(b[1] for b in bounds) - 28
    right = max(b[2] for b in bounds) + 12
    bottom = max(b[3] for b in bounds) + 12
    root = ET.Element("svg", xmlns="http://www.w3.org/2000/svg",
                      viewBox=f"{left} {top} {right-left} {bottom-top}")
    defs = ET.SubElement(root, "defs")
    dot = ET.SubElement(defs, "marker", id="tip", markerWidth="6", markerHeight="6",
                        refX="3", refY="3", markerUnits="userSpaceOnUse")
    ET.SubElement(dot, "circle", cx="3", cy="3", r="1.8", fill="black")
    for p in parts:
        x, y, u, v = p["rect"]
        ET.SubElement(root, "rect", {"id": p["part_id"], "x": str(x), "y": str(y),
                      "width": str(u-x), "height": str(v-y), "fill": "none",
                      "stroke": "black", "stroke-width": "0.8"})
    for p in parts:
        x, y, u, v = p["rect"]
        tx, ty = p.get("expected_tip", ((x+u)/2, (y+v)/2))
        anchor = (x+u)/2
        g = ET.SubElement(root, "g")
        ET.SubElement(g, "text", {"x": str(anchor), "y": str(y-12),
                      "font-family": "sans-serif", "font-size": "9",
                      "text-anchor": "middle"}).text = p["numeral"]
        ET.SubElement(g, "line", {"x1": str(anchor), "y1": str(y-10),
                      "x2": str(tx), "y2": str(ty), "stroke": "black",
                      "stroke-width": "0.65", "marker-end": "url(#tip)"})
    ET.indent(root)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--spec", type=Path, default=Path("spec.txt"))
    cli.add_argument("--parts", type=Path, default=Path("parts.json"))
    cli.add_argument("-o", type=Path, default=Path("diagram.svg"))
    args = cli.parse_args()
    if args.o.resolve() in {args.spec.resolve(), args.parts.resolve()}:
        cli.error("Use a separate output file")
    args.o.write_bytes(generate(args.spec.read_bytes(), json.loads(args.parts.read_bytes())))
