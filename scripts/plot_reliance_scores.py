#!/usr/bin/env python3
"""Remove D and evenly space the remaining differences in the original vector figure.

Requires pypdf and the local thesis Git history. No statistical values are changed.
"""

import argparse
import io
from pathlib import Path
import re
import subprocess

from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject, NameObject


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sync-thesis", action="store_true")
    args = parser.parse_args()
    data_dir = Path(__file__).resolve().parents[1]
    thesis_dir = data_dir.parent / "thesis"
    original = subprocess.run(
        ["git", "show", "4c0529d0048eeb5b8751d7d0ff0cf9d8ca0ee55b:"
         "figures/Figure_Reliance_Scores.pdf"],
        cwd=thesis_dir, capture_output=True, check=True,
    ).stdout
    reader = PdfReader(io.BytesIO(original))
    content = reader.pages[0].get_contents().get_data().decode("latin-1")
    # Repeated D values use four shared marker paths with nested graphics states.
    repeated_d = re.compile(
        r"\bq\s+261\.2196793478 57\.86352 131\.0086956522 160\.776 re W n"
        r"(?:(?!\bQ\b).)*?/M(?:67|68|69|70) Do(?:(?!\bQ\b).)*?\bQ\s+Q\b",
        re.S,
    )
    repeated_groups = repeated_d.findall(content)
    assert len(repeated_groups) == 4
    without_repeats = repeated_d.sub("", content)
    clipped_artist = re.compile(
        r"\bq\s+261\.2196793478 57\.86352 131\.0086956522 160\.776 re W n.*?\bQ\b",
        re.S,
    )
    removed = []

    def remove_d_artist(match):
        block = match.group(0)
        xs = []
        for operands, _ in re.findall(
            r"((?:[-+]?\d+(?:\.\d*)?\s+)+)([mlc])\b", block
        ):
            xs.extend(float(x) for x in operands.split()[::2])
        # Only the D points, D mean, and D interval lie wholly to the right of x=350.
        # Grid lines span the complete panel and are retained.
        if xs and min(xs) > 350:
            removed.append(block)
            return ""
        return block

    updated = clipped_artist.sub(remove_d_artist, without_repeats)
    assert len(removed) == 48
    assert sum(block.rstrip().endswith("S\nQ") for block in removed) == 2
    d_label = re.compile(
        r"\bq\s+1 0 -0 1 363\.3718532609 43\.26952 cm\s+BT.*?ET\s+Q\b",
        re.S,
    )
    matches = d_label.findall(updated)
    assert len(matches) == 1 and "\x00D" in matches[0]
    updated = d_label.sub("", updated)
    # The entire stream is retained byte for byte, apart from these D artists.
    expected = content
    for block in repeated_groups + removed + matches:
        expected = expected.replace(block, "", 1)
    assert updated == expected

    # Spread the remaining two categories over the original right-hand panel.
    # Translate their complete artists horizontally, retaining every y coordinate,
    # point, font, colour, mean, interval, and axis from the source figure.
    axis_left, axis_width = 261.2196793478, 131.0086956522
    shifts = {
        "RSR": axis_left + axis_width * .25 - 282.3501141304,
        "RAIR": axis_left + axis_width * .75 - 324.6109836957,
    }
    shifted = {"RSR": 0, "RAIR": 0}
    complete_artist = re.compile(
        r"\bq\s+261\.2196793478 57\.86352 131\.0086956522 160\.776 re W n"
        r"(?:(?!\b[qQ]\b).)*(?:\bq(?:(?!\b[qQ]\b).)*\bQ"
        r"(?:(?!\b[qQ]\b).)*)?\bQ\b",
        re.S,
    )

    def translate(block, measure):
        return f"q\n1 0 0 1 {shifts[measure]:.10f} 0 cm\n{block}\nQ"

    def space_artist(match):
        block = match.group(0)
        xs = []
        for operands, _ in re.findall(
            r"((?:[-+]?\d+(?:\.\d*)?\s+)+)([mlc])\b", block
        ):
            xs.extend(float(x) for x in operands.split()[::2])
        marker_origin = re.search(r"1 0 0 1 ([\d.]+) [\d.]+ cm /M\d+ Do", block)
        if marker_origin:
            xs = [float(marker_origin[1])]
        measure = None
        if xs and 270 < min(xs) and max(xs) < 305:
            measure = "RSR"
        elif xs and 310 < min(xs) and max(xs) < 350:
            measure = "RAIR"
        if measure:
            shifted[measure] += 1
            return translate(block, measure)
        return block

    updated = complete_artist.sub(space_artist, updated)
    assert shifted == {"RSR": 28, "RAIR": 34}
    for position, measure in [("272.8501141304", "RSR"),
                              ("314.1109836957", "RAIR")]:
        label = re.compile(
            rf"\bq\s+1 0 -0 1 {re.escape(position)} 43\.26952 cm\s+BT.*?ET\s+Q\b",
            re.S,
        )
        assert len(label.findall(updated)) == 1
        updated = label.sub(lambda match: translate(match.group(0), measure), updated)

    writer = PdfWriter()
    writer.append(reader)
    writer.add_metadata(dict(reader.metadata))
    stream = DecodedStreamObject()
    stream.set_data(updated.encode("latin-1"))
    writer.pages[0][NameObject("/Contents")] = writer._add_object(stream)
    output_dir = data_dir / "analysis" / "reliance-scores"
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / "Figure_Reliance_Scores.pdf"
    with output.open("wb") as target:
        writer.write(target)
    if args.sync_thesis:
        (thesis_dir / "figures" / output.name).write_bytes(output.read_bytes())
    print("Original styling retained. D removed; dRSR and dRAIR evenly spaced.")
    print(output)


if __name__ == "__main__":
    main()
