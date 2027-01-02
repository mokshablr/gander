#!/usr/bin/env python3
"""
Writes viewer/lib/pptx/presets.js: how each of the format's preset shapes is drawn.

The format defines its 187 presets as guides, sums over the shape's size and adjustments, and
paths through them. Apache POI publishes those definitions as XML, which fetch-viewer-libs.sh
downloads and hands to this. What a viewer has no use for, the handles and the places a
connector joins, is left out, and the rest packed to a line a shape, which pptx-shapes.js reads:

    adjustments | guides | text rectangle | paths

    python3 scripts/make-pptx-presets.py presetShapeDefinitions.xml presets.js
"""

import sys
import xml.etree.ElementTree as ET

LETTERS = {"moveTo": "M", "lnTo": "L", "cubicBezTo": "C", "quadBezTo": "Q", "close": "Z"}


def local(element):
    return element.tag.split("}")[-1]


def child(shape, name):
    return next((c for c in shape if local(c) == name), ())


def guides(shape, name):
    return ";".join(f"{gd.get('name')} {' '.join(gd.get('fmla').split())}" for gd in child(shape, name))


def path(element):
    """A path's own grid, fill and stroke where it gives them, then its steps."""
    words = [f"{short}={element.get(name)}" for short, name in
             (("w", "w"), ("h", "h"), ("fill", "fill"), ("stroke", "stroke")) if element.get(name)]
    for step in element:
        if local(step) == "arcTo":
            words += ["A"] + [step.get(name) for name in ("wR", "hR", "stAng", "swAng")]
        else:
            words += [LETTERS[local(step)]] + [point.get(axis) for point in step for axis in "xy"]
    return " ".join(words)


def packed(shape):
    rect = child(shape, "rect")
    sides = " ".join(rect.get(side) for side in "ltrb") if len(getattr(rect, "attrib", ())) else ""
    return "|".join([guides(shape, "avLst"), guides(shape, "gdLst"), sides,
                     ";".join(path(p) for p in child(shape, "pathLst"))])


def main(source, target):
    shapes = ET.parse(source).getroot()
    lines = [f'  {local(s)}: "{packed(s)}"' for s in sorted(shapes, key=local)]
    with open(target, "w", encoding="utf-8", newline="\n") as out:
        out.write("/* Preset shapes of ECMA-376, from Apache POI's presetShapeDefinitions.xml (Apache-2.0).\n"
                  " * Made by scripts/make-pptx-presets.py; do not edit. */\n"
                  "var VW_PRESETS = {\n" + ",\n".join(lines) + "\n};\n")
    print(f"wrote {len(lines)} presets")


if __name__ == "__main__":
    main(*sys.argv[1:])
