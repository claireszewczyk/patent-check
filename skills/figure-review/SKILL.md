---
name: figure-review
description: Check one trusted synthetic SVG block diagram against a human-approved local parts map and text.
---
Use the package root two directories above this file. Keep files offline. Work on copies. Confirm the user supplied an approved map. Never infer or revise that map to make a drawing pass.
Use python3 generate_svg.py with explicit --spec, --parts and a new -o path only when asked to generate a drawing. To review an existing SVG, skip generation.
Run python3 check_svg.py with --spec, --parts, --svg and a fresh -o report path. Read the JSON even on a nonzero exit. Report status, source spans, expected targets and actual hits. Quote the report disclaimer. Refer uncertainty to a human. Never claim legal compliance or submit a filing.
