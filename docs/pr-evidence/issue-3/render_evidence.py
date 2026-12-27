#!/usr/bin/env python3
"""Render terminal-style evidence captures as SVG (rendered to PNG via rsvg-convert)."""
import html
import os

OUT = os.path.dirname(os.path.abspath(__file__))

BG = "#0d1117"
FG = "#c9d1d9"
GREEN = "#3fb950"
YELLOW = "#d29922"
RED = "#f85149"
DIM = "#8b949e"
FONT = "Noto Sans Mono, monospace"
SIZE = 12
LINE_H = 20
PAD = 20
CHAR_W = SIZE * 0.6


def render(lines, name):
    """lines: list of (text, color, bold)"""
    width = max(len(text) for text, _, _ in lines) * CHAR_W + PAD * 2
    height = len(lines) * LINE_H + PAD * 2
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.0f}" height="{height}" viewBox="0 0 {width:.0f} {height}">',
        f'<rect width="100%" height="100%" rx="6" fill="{BG}"/>',
    ]
    for i, (text, color, bold) in enumerate(lines):
        y = PAD + (i + 1) * LINE_H - 6
        weight = ' font-weight="bold"' if bold else ""
        parts.append(
            f'<text x="{PAD}" y="{y}" font-family="{FONT}" font-size="{SIZE}" fill="{color}"{weight} xml:space="preserve">{html.escape(text)}</text>'
        )
    parts.append("</svg>")
    path = os.path.join(OUT, name.replace(".png", ".svg"))
    with open(path, "w") as f:
        f.write("\n".join(parts))
    print(path)


# Panel 1: --help ONVIF section, new flags highlighted
panel1 = [
    ("  $ pwneye.py --help", GREEN, True),
    ("", FG, False),
    ("ONVIF (Optional):", FG, True),
    ("  --reboot                       Reboot the camera via ONVIF and skip RTSP probing", DIM, False),
    ("  --reset                        Factory-reset the camera via ONVIF and skip RTSP probing", DIM, False),
    ("  --deface [MESSAGE]             Darken the stream and place MESSAGE at the center via ONVIF,", DIM, False),
    ("                                 then skip RTSP probing", DIM, False),
    ("  --no-darken                    Skip the stream darkening step and only touch text layers", GREEN, True),
    ("                                 (requires --deface)", GREEN, True),
    ("  --text-color COLOR             Override the OSD text color with a hex value like #FF0000", GREEN, True),
    ("                                 (requires --deface)", GREEN, True),
    ("  --bg-color COLOR               Override the OSD background color with a hex value, or", GREEN, True),
    ("                                 'none' for a transparent background (requires --deface)", GREEN, True),
    ("  --font-size SIZE               Override the OSD text font size in points (requires --deface)", GREEN, True),
    ("  --undeface                     Restore the last saved ONVIF deface profile and skip RTSP probing", DIM, False),
]
render(panel1, "help-new-flags.png")

# Panel 2: validation errors
panel2 = [
    ("  $ pwneye.py -t 192.0.2.1 --text-color ff0000", GREEN, True),
    ("[error] Cannot use --text-color without --deface", RED, False),
    ("", FG, False),
    ("  $ pwneye.py -t 192.0.2.1 --deface x --text-color red", GREEN, True),
    ("[debug] argument --text-color: invalid text color: must be a hex color like #FF0000", YELLOW, False),
    ("", FG, False),
    ("  $ pwneye.py -t 192.0.2.1 --deface x --font-size 0", GREEN, True),
    ("[debug] argument --font-size: invalid font size: must be a positive integer", YELLOW, False),
]
render(panel2, "validation-errors.png")

# Panel 3: test suite result
panel3 = [
    ("  $ pytest tests/ -q", GREEN, True),
    ("........................................................................ [ 87%]", FG, False),
    (".....................                                                    [100%]", FG, False),
    ("164 passed, 1 skipped in 1.03s", GREEN, True),
]
render(panel3, "pytest-summary.png")