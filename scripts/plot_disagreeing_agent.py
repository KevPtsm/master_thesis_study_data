#!/usr/bin/env python3
"""Show estimated RAIR and RSR from the original vector figure.

Requires pypdf and the local thesis Git history. Statistical values, fonts,
colours, and confidence intervals are preserved. The RSR panel uses one minus
the original probability of switching to incorrect advice.
"""

import argparse
import io
from pathlib import Path
import re
import subprocess

from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject, NameObject, RectangleObject


def layout_panels(page, content, reference):
    """Reflow the original vector data using the reference figure's dimensions."""
    fonts = page["/Resources"]["/Font"]
    widths = {}
    for name in ("/F1", "/F2"):
        entries = fonts[name].get_object()["/DescendantFonts"][0].get_object()["/W"]
        mapping = {}
        index = 0
        while index < len(entries):
            start, values = int(entries[index]), entries[index + 1]
            assert isinstance(values, list)
            mapping.update({start + offset: float(value) for offset, value in enumerate(values)})
            index += 2
        widths[name] = mapping
    commands = []

    def text(label, x, y, font="/F1", align="left", rotate=False,
             colour=".0862745098 .0862745098 .168627451"):
        width = sum(widths[font][ord(char)] for char in label) * .009
        offset = {"left": 0, "center": width / 2, "right": width}[align]
        if rotate:
            y -= offset
            matrix = f"0 1 -1 0 {x:.8f} {y:.8f}"
        else:
            x -= offset
            matrix = f"1 0 0 1 {x:.8f} {y:.8f}"
        commands.append(f"q {colour} rg BT {font} 9 Tf {matrix} Tm <{label.encode('utf-16-be').hex()}> Tj ET Q")

    def line(x1, y1, x2, y2, colour, width):
        commands.append(f"q {colour} RG {width} w {x1:.8f} {y1:.8f} m {x2:.8f} {y2:.8f} l S Q")

    def circle(x, y, colour):
        radius, control = 3.3, 3.3 * .5522847498
        commands.append(
            f"q {colour} rg 1 G 1.2 w {x + radius:.8f} {y:.8f} m "
            f"{x + radius:.8f} {y + control:.8f} {x + control:.8f} {y + radius:.8f} {x:.8f} {y + radius:.8f} c "
            f"{x - control:.8f} {y + radius:.8f} {x - radius:.8f} {y + control:.8f} {x - radius:.8f} {y:.8f} c "
            f"{x - radius:.8f} {y - control:.8f} {x - control:.8f} {y - radius:.8f} {x:.8f} {y - radius:.8f} c "
            f"{x + control:.8f} {y - radius:.8f} {x + radius:.8f} {y - control:.8f} {x + radius:.8f} {y:.8f} c B Q"
        )

    source = content.decode("latin-1")
    segments = [tuple(map(float, match)) for match in re.findall(
        r"([-\d.]+) ([-\d.]+) m\s+([-\d.]+) ([-\d.]+) l\s+S", source
    )]
    # Axis positions, width, font size, and overall dimensions match Figure 5.9.
    target_lefts = (44.54775, 242.83875)
    target_width = 152.8434782609
    bottom, top = 31.748, 169.142
    colours = (".6039215686 .6039215686 .6823529412", ".0862745098 .0862745098 .168627451")
    for panel, (old_left, new_left, title) in enumerate(zip(
        (44.54775, 175.2485192308), target_lefts, ("(a) RAIR trials", "(b) RSR trials")
    )):
        old_width = 90.1384615385

        def new_x(value):
            return new_left + (value - old_left) / old_width * target_width

        def new_y(value):
            probability = (value - 31.748) / 155.232
            if panel == 1:
                probability = 1 - probability
            return bottom + probability * (top - bottom)

        for tick in range(0, 101, 20):
            y = bottom + tick / 100 * (top - bottom)
            line(new_left, y, new_left + target_width, y, ".8941176471 .8941176471 .9333333333", .8)
            text(f"{tick}%", new_left - 4, y - 4.797, align="right", colour=".4784313725 .4784313725 .5490196078")
        line(new_left, bottom, new_left + target_width, bottom, ".2901960784 .2901960784 .3607843137", .8)
        text(title, new_left, 177.142, font="/F2")
        text("RAIR" if panel == 0 else "RSR", new_left - 32.79375, (bottom + top) / 2, font="/F2", align="center", rotate=True)
        category_xs = (old_left + old_width * 2 / 9, old_left + old_width * 7 / 9)
        text("All agree", new_x(category_xs[0]), 17.154, align="center")
        text("One", new_x(category_xs[1]), 17.154, align="center")
        text("disagrees", new_x(category_xs[1]), 4.86, align="center")
        intervals = [s for s in segments if abs(s[0] - s[2]) < 1e-7 and old_left < s[0] < old_left + old_width]
        trends = [s for s in segments if old_left < s[0] < s[2] < old_left + old_width and abs(s[2] - s[0] - 50.076923) < .001]
        assert len(intervals) == 4 and len(trends) == 2, panel
        # Two intervals per OP. Sort by x to associate each with its original line.
        for op, trend in enumerate(sorted(trends, key=lambda s: s[0])):
            colour = colours[op]
            matching = [s for s in intervals if min(abs(s[0] - trend[0]), abs(s[0] - trend[2])) < 1e-6]
            assert len(matching) == 2
            for x1, y1, x2, y2 in matching:
                line(new_x(x1), new_y(y1), new_x(x2), new_y(y2), colour, 1.2)
            x1, y1, x2, y2 = trend
            line(new_x(x1), new_y(y1), new_x(x2), new_y(y2), colour, 2)
            circle(new_x(x1), new_y(y1), colour)
            circle(new_x(x2), new_y(y2), colour)
    for x, label, colour in ((72, "Subagents", colours[0]), (207, "Agent teams", colours[1])):
        line(x, 201.5, x + 18, 201.5, colour, 2)
        circle(x + 9, 201.5, colour)
        text(label, x + 23, 198.3)
    stream = DecodedStreamObject()
    stream.set_data(("\n".join(commands) + "\n").encode("ascii"))
    page[NameObject("/Contents")] = stream
    page.mediabox = RectangleObject(reference.mediabox)
    page.cropbox = RectangleObject(reference.mediabox)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sync-thesis", action="store_true")
    args = parser.parse_args()
    data_dir = Path(__file__).resolve().parents[1]
    thesis_dir = data_dir.parent / "thesis"
    original = subprocess.run(
        ["git", "show", "4c0529d0048eeb5b8751d7d0ff0cf9d8ca0ee55b:"
         "figures/Figure_Disagreeing_Agent.pdf"],
        cwd=thesis_dir, capture_output=True, check=True,
    ).stdout
    reader = PdfReader(io.BytesIO(original))
    page = reader.pages[0]
    content = page.get_contents().get_data()
    third_panel = b"/A1 gs 1 g 0 j 0 w 0 G 1 g\n\n305.949288 31.748 m"
    assert content.count(third_panel) == 1
    retained = content[:content.index(third_panel)]
    reference = PdfReader(thesis_dir / "figures" / "Figure_Details_Block.pdf").pages[0]
    layout_panels(page, retained, reference)
    writer = PdfWriter()
    writer.add_page(page)
    output_dir = data_dir / "analysis" / "disagreeing-agent"
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / "Figure_Disagreeing_Agent.pdf"
    with output.open("wb") as handle:
        writer.write(handle)
    text = PdfReader(output).pages[0].extract_text()
    assert "RAIR trials" in text and "RSR trials" in text
    assert "Agreement trials" not in text
    assert "Switching" not in text
    if args.sync_thesis:
        (thesis_dir / "figures" / output.name).write_bytes(output.read_bytes())
    print(output)


if __name__ == "__main__":
    main()
