# Figure review v0.1

Open **Start Here.html** locally. Switch between the original drawing and a copy whose connector pointers have been exchanged. Both still contain all eight numbers. The comparison is static and works offline.

## Reproduce the checks

Use Python 3.10 or later in this folder. No installs, accounts or network access required.

    python3 generate_svg.py
    python3 check_svg.py
    python3 test_cases.py
    python3 demo.py
    python3 check_svg.py --svg swapped.svg -o swapped-report.json

The final command intentionally exits 1. The first six tests cover an intact drawing, exchanged tips, an invented label, a duplicate replacing a required label, a tip in empty space and a shared edge. Six more cover changed text, unsupported transforms, edited bounds, hidden labels, repeated mentions and incorrect spans.

## Scope

Use trusted local synthetic examples. Keep approved inputs separate from outputs. The generator accepts --spec, --parts and -o. The checker independently reads those two inputs and --svg, writing JSON to -o. Output paths are overwritten. The demo rebuilds only the supplied example. No web service, model calls, telemetry or commercial dependencies.

The approved parts-mapping-v0.1 JSON is authoritative. Numeral spans use zero-based UTF-8 bytes with the end excluded. Each numeral maps to one part ID and a rectangle [left, top, right, bottom]. Adjacent boundaries are allowed. The generator uses expected_tip or the center. The checker tests strict containment rather than requiring the exact center.

Only the generator's SVG subset is supported. Use a single view, axis-aligned rectangles and one plain text label paired with one line per group. The final line coordinate is the pointer tip. Preserve the original marker, units and styling. General editor output, arbitrary prose, scanned drawings, complex typography and untrusted files are outside scope. Label bounds are estimates. The checker cannot judge whether the approved map itself is correct.

Exit 0 PASS means no findings in this limited check. Exit 1 FAIL means a detected mismatch. Exit 2 HUMAN_REVIEW means uncertain inputs or geometry, taking priority over any failures. Read all findings. A changed source requires renewed human approval. Review the rendered figure manually.

Drafting aid only. This is not legal advice, not a patentability or filing opinion, and not a substitute for review by a registered patent practitioner. A passing check does not mean a drawing meets USPTO requirements.

If this saves you an afternoon, leaving a star helps other people find the repo.
