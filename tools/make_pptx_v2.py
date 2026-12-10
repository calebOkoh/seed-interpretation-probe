"""Build the designed progress deck as a .pptx (version 2).

Standard library only. Unlike `make_pptx.py`, which lays out text, this builds actual
vector graphics -- flow diagrams, a state machine, a Gantt-style timeline, a bar chart and
status cards -- from DrawingML preset shapes.

Usage:  python3 tools/make_pptx_v2.py [-o docs/presentation/P1_progress_v2.pptx]
"""

from __future__ import annotations

import argparse
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "docs" / "presentation" / "P1_progress_v2.pptx"

W, H = 12192000, 6858000          # 16:9
M = 685800                        # left/right margin
CONTENT_W = W - 2 * M

# palette
INK = "16222E"
BODY = "48596B"
MUTE = "93A1B0"
BLUE = "2F6FEB"
NAVY = "122B4A"
GREEN = "0E9F6E"
RED = "E02424"
AMBER = "D97706"
VIOLET = "7C3AED"
TEAL = "0E7490"
PAPER = "F4F7FB"
CLOUD = "E3EAF4"
WHITE = "FFFFFF"

_sid = [10]


def nid() -> int:
    _sid[0] += 1
    return _sid[0]


def pt(v: float) -> int:
    return int(v * 12700)


def runs(text: str, size: float, colour: str, bold: bool, font: str, align: str, spc: int = 0) -> str:
    if text == "":
        return f'<a:p><a:pPr algn="{align}"/></a:p>'
    return (
        f'<a:p><a:pPr algn="{align}"><a:lnSpc><a:spcPct val="100000"/></a:lnSpc></a:pPr>'
        f'<a:r><a:rPr lang="en-US" sz="{int(size * 100)}" b="{1 if bold else 0}" '
        f'spc="{spc}" dirty="0"><a:solidFill><a:srgbClr val="{colour}"/></a:solidFill>'
        f'<a:latin typeface="{font}"/></a:rPr><a:t>{escape(text)}</a:t></a:r></a:p>'
    )


def shape(x: int, y: int, cx: int, cy: int, *, preset: str = "rect", fill: str | None = None,
          line: str | None = None, line_w: int = 12700, lines: list[tuple] | None = None,
          align: str = "ctr", anchor: str = "ctr", font: str = "Helvetica Neue",
          rot: int | None = None, adj: str = "", ins: int = 91440) -> str:
    """One shape. `lines` = list of (text, size, colour, bold)."""
    fill_xml = f'<a:solidFill><a:srgbClr val="{fill}"/></a:solidFill>' if fill else "<a:noFill/>"
    line_xml = (
        f'<a:ln w="{line_w}"><a:solidFill><a:srgbClr val="{line}"/></a:solidFill></a:ln>'
        if line else '<a:ln><a:noFill/></a:ln>'
    )
    body = "".join(runs(t, s, c, b, font, align) for t, s, c, b in (lines or []))
    rot_xml = f' rot="{rot}"' if rot is not None else ""
    geom = f'<a:prstGeom prst="{preset}"><a:avLst>{adj}</a:avLst></a:prstGeom>'
    return (
        f'<p:sp><p:nvSpPr><p:cNvPr id="{nid()}" name="s{_sid[0]}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
        f'<p:spPr><a:xfrm{rot_xml}><a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
        f'{geom}{fill_xml}{line_xml}</p:spPr>'
        f'<p:txBody><a:bodyPr lIns="{ins}" rIns="{ins}" tIns="45720" bIns="45720" '
        f'anchor="{anchor}" wrap="square"><a:normAutofit/></a:bodyPr><a:lstStyle/>'
        f'{body or "<a:p/>"}</p:txBody></p:sp>'
    )


def text(x: int, y: int, cx: int, cy: int, lines: list[tuple], *, align: str = "l",
         anchor: str = "t", font: str = "Helvetica Neue") -> str:
    return shape(x, y, cx, cy, preset="rect", fill=None, line=None, lines=lines,
                 align=align, anchor=anchor, font=font, ins=0)


def header(title: str, kicker: str = "") -> str:
    out = shape(0, 0, W, 300000, fill=NAVY)
    out += text(M, 430000, CONTENT_W, 560000, [(title, 28, INK, True)])
    if kicker:
        out += text(M, 980000, CONTENT_W, 300000, [(kicker, 13, BLUE, False)])
    out += shape(M, 1330000, 1500000, 30000, fill=BLUE)
    return out


def footer(i: int) -> str:
    return text(M, 6380000, CONTENT_W, 250000,
                [(f"Seed Interpretation Probe   ·   Caleb Okoh-Aihe   ·   {i}/11", 9.5, MUTE, False)])


def card(x, y, cx, cy, title, body_lines, accent=BLUE, fill=PAPER, title_size=13.5):
    out = shape(x, y, cx, cy, preset="roundRect", fill=fill, line=CLOUD, adj='<a:gd name="adj" fmla="val 6000"/>')
    out += shape(x, y, 46000, cy, fill=accent)
    out += text(x + 300000, y + 230000, cx - 560000, 400000, [(title, title_size, INK, True)])
    out += text(x + 300000, y + 680000, cx - 560000, cy - 820000,
                [(l, 11, BODY, False) for l in body_lines])
    return out


def chip(x, y, cx, cy, label, colour, fill=None, size=11):
    return shape(x, y, cx, cy, preset="roundRect", fill=fill or WHITE, line=colour, line_w=15875,
                 lines=[(label, size, colour, True)], adj='<a:gd name="adj" fmla="val 25000"/>')


def box(x, y, cx, cy, label, *, fill=WHITE, line=CLOUD, colour=INK, size=11.5, bold=True, sub=None):
    ls = [(label, size, colour, bold)]
    if sub:
        ls.append((sub, 9.5, MUTE, False))
    return shape(x, y, cx, cy, preset="roundRect", fill=fill, line=line, line_w=15875,
                 lines=ls, adj='<a:gd name="adj" fmla="val 12000"/>')


def arrow_r(x, y, cx, cy=120000, colour=BLUE):
    return shape(x, y, cx, cy, preset="rightArrow", fill=colour,
                 adj='<a:gd name="adj1" fmla="val 50000"/><a:gd name="adj2" fmla="val 45000"/>')


def arrow_d(x, y, cy, cx=120000, colour=BLUE):
    return shape(x, y, cx, cy, preset="downArrow", fill=colour,
                 adj='<a:gd name="adj1" fmla="val 50000"/><a:gd name="adj2" fmla="val 45000"/>')


# ------------------------------------------------------------------ slide builders


def slide1() -> str:
    out = shape(0, 0, W, H, fill=NAVY)
    out += shape(0, 0, 150000, H, fill=BLUE)
    out += text(M + 200000, 1500000, 9500000, 500000,
                [("CIS-699  ·  APPLIED PROJECTS IN COMPUTER SCIENCE", 12, "7FA8E8", True)])
    out += text(M + 200000, 2050000, 10000000, 1100000,
                [("Seed Interpretation Probe", 48, WHITE, True)])
    out += shape(M + 200000, 3250000, 1200000, 26000, fill=BLUE)
    out += text(M + 200000, 3520000, 9200000, 900000,
                [("Does showing a behavioral counterexample get a better answer", 19, "C9D8EE", False),
                 ("than simply asking a question?", 19, "C9D8EE", False)])
    out += text(M + 200000, 5000000, 6000000, 800000,
                [("Caleb Okoh-Aihe", 16, WHITE, True),
                 ("Progress review  ·  Weeks 1–7 of 13", 12, "8FA6C4", False)])
    for i, (lbl, val) in enumerate((("WEEKS DONE", "7"), ("SPECIFICATIONS", "12"), ("LIVE BUILDS", "12"))):
        x = 7900000 + i * 1350000
        out += text(x, 5000000, 1250000, 300000, [(val, 26, BLUE, True)])
        out += text(x, 5420000, 1250000, 250000, [(lbl, 8.5, "8FA6C4", True)])
    return out


def slide2() -> str:
    out = header("The problem, in plain words", "A correct build of an incorrect reading")
    out += card(M, 1650000, 3250000, 1750000, "You write this",
                ["“Bookings may not", "overlap.”", "", "Unambiguous to its author."], BLUE)
    out += arrow_r(4100000, 2400000, 500000)
    out += card(4750000, 1650000, 3250000, 1750000, "They build this",
                ["10:00 end + 10:00 start", "= CONFLICT", "", "An equally valid reading."], AMBER)
    out += arrow_r(8150000, 2400000, 500000)
    out += card(8800000, 1650000, 2700000, 1750000, "You get this",
                ["Rejected bookings", "that were never intended.", "", "No defect occurred."], RED)
    out += shape(M, 3750000, CONTENT_W, 1150000, preset="roundRect", fill=PAPER, line=CLOUD,
                 lines=[("Does a booking that ENDS at 10:00 collide with one that STARTS at 10:00?", 17, INK, True),
                        ("The sentence does not say. Both answers are reasonable English — only one is what you meant.", 12.5, BODY, False)],
                 adj='<a:gd name="adj" fmla="val 8000"/>')
    out += text(M, 5150000, CONTENT_W, 600000,
                [("So: is it better to ASK A QUESTION, or to SHOW THE BEHAVIOR that differs?", 15, BLUE, True)], align="ctr")
    out += footer(2)
    return out


def slide3() -> str:
    out = header("The example everything is built on", "Two readings agree on every input except one")
    # timeline
    ty = 1950000
    out += text(M, ty - 330000, 4000000, 250000, [("THE TOUCHING BOOKINGS", 9.5, MUTE, True)])
    out += shape(M, ty, 2600000, 420000, preset="roundRect", fill=BLUE,
                 lines=[("Booking A   9:00 – 10:00", 11, WHITE, True)],
                 adj='<a:gd name="adj" fmla="val 25000"/>')
    out += shape(M + 2600000, ty + 520000, 2600000, 420000, preset="roundRect", fill=VIOLET,
                 lines=[("Booking B   10:00 – 11:00", 11, WHITE, True)],
                 adj='<a:gd name="adj" fmla="val 25000"/>')
    out += shape(M + 2580000, ty - 120000, 36000, 1250000, fill=RED)
    out += text(M + 2680000, ty + 1050000, 2000000, 250000, [("shared boundary at 10:00", 10, RED, True)])

    # two readings and verdicts
    bx = 6200000
    out += text(bx, ty - 330000, 5000000, 250000, [("THE SAME INPUT, TWO READINGS", 9.5, MUTE, True)])
    out += box(bx, ty, 2550000, 760000, "Reading A", fill=PAPER, line=CLOUD,
               sub="half-open  [9:00, 10:00)")
    out += box(bx + 2750000, ty, 2550000, 760000, "Reading B", fill=PAPER, line=CLOUD,
               sub="closed  [9:00, 10:00]")
    out += arrow_d(bx + 1215000, ty + 850000, 300000)
    out += arrow_d(bx + 3965000, ty + 850000, 300000)
    out += chip(bx, ty + 1220000, 2550000, 480000, "ACCEPT", GREEN, "ECFBF4", 14)
    out += chip(bx + 2750000, ty + 1220000, 2550000, 480000, "REJECT", RED, "FEF0F0", 14)

    out += shape(M, 4300000, CONTENT_W, 900000, preset="roundRect", fill=NAVY,
                 lines=[("Same rule. Same input. Different behavior.", 18, WHITE, True),
                        ("That one input is the counterexample — it turns an argument about wording into a choice between two outcomes.", 11.5, "A9C0DE", False)],
                 adj='<a:gd name="adj" fmla="val 10000"/>')
    out += footer(3)
    return out


def slide4() -> str:
    out = header("The research question and the three conditions",
                 "Same agent, same budget, same feedback — only the seed differs")
    specs = [
        (BLUE, "ORIGINAL", "control", ["the ambiguous text,", "unchanged", "", "nobody asked anything"]),
        (AMBER, "QUESTION-ONLY", "the baseline to beat", ["text + answers to", "plain questions", "", "ordinary clarification"]),
        (GREEN, "COUNTEREXAMPLE", "the treatment", ["text + answers to the", "SAME questions, each", "shown with the input", "that separates them"]),
    ]
    for i, (colour, name, role, body) in enumerate(specs):
        x = M + i * 3630000
        out += shape(x, 1620000, 3430000, 2650000, preset="roundRect", fill=WHITE, line=CLOUD,
                     adj='<a:gd name="adj" fmla="val 6000"/>')
        out += shape(x, 1620000, 3430000, 300000, fill=colour)
        out += text(x + 240000, 1680000, 3000000, 250000, [(name, 11.5, WHITE, True)])
        out += text(x + 240000, 2060000, 3000000, 250000, [(role.upper(), 9, colour, True)])
        out += text(x + 240000, 2420000, 3000000, 1600000, [(l, 11.5, BODY, False) for l in body])
    out += shape(M, 4500000, CONTENT_W, 780000, preset="roundRect", fill=PAPER, line=CLOUD,
                 lines=[("The only difference between the last two arms is the attachment.", 14, INK, True),
                        ("Identical question wording. Identical 3-interaction limit. If they differed in two ways, the study would measure nothing.", 11, BODY, False)],
                 adj='<a:gd name="adj" fmla="val 10000"/>')
    out += footer(4)
    return out


def slide5() -> str:
    out = header("How the system works, end to end", "Ambiguity in, confirmed behavior out")
    y = 1700000
    bw, bh, gap = 2050000, 820000, 290000
    steps = [("Specification", "ambiguous text", BLUE),
             ("Find ambiguity", "two readings, tied to\nexact words", BLUE),
             ("Execute both", "real code over a\ngrid of inputs", VIOLET),
             ("Disagree?", "the decision point", AMBER)]
    for i, (t, s, c) in enumerate(steps):
        x = M + i * (bw + gap)
        out += box(x, y, bw, bh, t, sub=s.replace("\n", "  "), fill=WHITE, line=CLOUD)
        out += shape(x, y, bw, 26000, fill=c)
        if i < len(steps) - 1:
            out += arrow_r(x + bw + 60000, y + 350000, gap - 120000)
    # branches
    out += arrow_d(M + 3 * (bw + gap) + 950000, y + bh + 60000, 260000, colour=AMBER)
    out += shape(M + 3 * (bw + gap) - 900000, y + bh + 420000, 1900000, 600000, preset="roundRect",
                 fill="FEF0F0", line=RED, line_w=15875,
                 lines=[("REJECTED", 11, RED, True), ("not a real ambiguity", 9, BODY, False)],
                 adj='<a:gd name="adj" fmla="val 15000"/>')
    out += shape(M + 3 * (bw + gap) + 1150000, y + bh + 420000, 1900000, 600000, preset="roundRect",
                 fill="ECFBF4", line=GREEN, line_w=15875,
                 lines=[("COUNTEREXAMPLE", 10.5, GREEN, True), ("the separating input", 9, BODY, False)],
                 adj='<a:gd name="adj" fmla="val 15000"/>')
    # second row
    y2 = 4000000
    row2 = [("Ask the owner", "max 3 interactions", TEAL),
            ("Revised seed", "original text +\nconfirmed answers only", TEAL),
            ("Agent builds", "fresh context,\n3 attempts", GREEN),
            ("Score", "against the withheld\nboundary input", GREEN)]
    for i, (t, s, c) in enumerate(row2):
        x = M + i * (bw + gap)
        out += box(x, y2, bw, bh, t, sub=s.replace("\n", "  "), fill=WHITE, line=CLOUD)
        out += shape(x, y2, bw, 26000, fill=c)
        if i < len(row2) - 1:
            out += arrow_r(x + bw + 60000, y2 + 350000, gap - 120000, colour=TEAL)
    out += text(M, y2 + bh + 150000, CONTENT_W, 300000,
                [("Unanswered questions are carried as UNRESOLVED and are not converted into requirements.", 11, MUTE, False)])
    out += footer(5)
    return out


def slide6() -> str:
    out = header("The states a build passes through", "Reset between every build — nothing carries forward")
    y = 1680000
    bw, bh = 1850000, 700000
    states = [("FRESH CONTEXT", BLUE), ("WORKSPACE", BLUE), ("ATTEMPT  n/3", VIOLET),
              ("PUBLIC CHECKS", AMBER)]
    for i, (t, c) in enumerate(states):
        x = M + i * (bw + 330000)
        out += shape(x, y, bw, bh, preset="roundRect", fill=WHITE, line=c, line_w=19050,
                     lines=[(t, 11, c, True)], adj='<a:gd name="adj" fmla="val 14000"/>')
        if i < 3:
            out += arrow_r(x + bw + 70000, y + 290000, 190000)
    # retry loop
    out += shape(M + 3 * (bw + 330000) + 300000, y + 180000, 300000, 330000, preset="leftArrow",
                 fill=AMBER, rot=5400000)
    out += text(M + 2 * (bw + 330000), y + bh + 120000, 2500000, 300000,
                [("↑ retry with feedback, budget −1", 10, AMBER, True)])
    # outcomes
    y2 = 3050000
    out += shape(M + 3 * (bw + 330000), y2, bw, bh, preset="roundRect", fill="ECFBF4",
                 line=GREEN, line_w=19050, lines=[("HIDDEN CHECK", 11, GREEN, True)],
                 adj='<a:gd name="adj" fmla="val 14000"/>')
    out += shape(M + 3 * (bw + 330000) + 2200000, y2, 1500000, bh, preset="roundRect", fill=NAVY,
                 lines=[("RESET", 11, WHITE, True)], adj='<a:gd name="adj" fmla="val 14000"/>')
    out += arrow_r(M + 3 * (bw + 330000) + bw + 70000, y2 + 290000, 260000, colour=GREEN)
    # legend
    out += shape(M, 4150000, 5200000, 1550000, preset="roundRect", fill=PAPER, line=CLOUD,
                 adj='<a:gd name="adj" fmla="val 7000"/>')
    out += shape(M, 4150000, 46000, 1550000, fill=GREEN)
    out += text(M + 300000, 4330000, 4500000, 300000, [("PUBLIC CHECKS  —  shown to the builder", 11.5, GREEN, True)])
    out += text(M + 300000, 4680000, 4600000, 900000,
                [("The inputs on which both readings AGREE.", 11, BODY, False),
                 ("They reveal nothing about the answer, and are", 11, BODY, False),
                 ("identical for all three conditions.", 11, BODY, False)])
    out += shape(M + 5600000, 4150000, 5200000, 1550000, preset="roundRect", fill=PAPER, line=CLOUD,
                 adj='<a:gd name="adj" fmla="val 7000"/>')
    out += shape(M + 5600000, 4150000, 46000, 1550000, fill=RED)
    out += text(M + 5900000, 4330000, 4500000, 300000, [("HIDDEN CHECK  —  never shown", 11.5, RED, True)])
    out += text(M + 5900000, 4680000, 4600000, 900000,
                [("The one input where the readings DIFFER.", 11, BODY, False),
                 ("It is the score. If the builder could see it,", 11, BODY, False),
                 ("every condition would pass and the result would be uninformative.", 10.5, BODY, False)])
    out += footer(6)
    return out


def slide7() -> str:
    out = header("What exists today", "Weeks 1–7 complete · every week its own branch, note and evidence")
    y = 1700000
    seg = CONTENT_W // 13
    labels = ["Frame", "D1", "Cases", "Generator", "Owner", "Tool", "Runner",
              "Freeze", "Final run", "D3", "Package", "Rehearse", "D4"]
    for i, lab in enumerate(labels):
        x = M + i * seg
        done = i < 7
        out += shape(x + 12000, y, seg - 24000, 520000, preset="roundRect",
                     fill=BLUE if done else WHITE, line=BLUE if done else CLOUD, line_w=15875,
                     lines=[(str(i + 1), 12, WHITE if done else MUTE, True)],
                     adj='<a:gd name="adj" fmla="val 18000"/>')
        out += text(x, y + 580000, seg, 400000, [(lab, 8.5, BODY if done else MUTE, done)], align="ctr")
    out += shape(M, y + 1080000, CONTENT_W * 7 // 13, 26000, fill=BLUE)
    out += text(M, y + 1160000, 4000000, 250000, [("COMPLETE", 9.5, BLUE, True)])
    out += text(M + CONTENT_W * 7 // 13, y + 1160000, 4000000, 250000, [("AHEAD", 9.5, MUTE, True)])

    stats = [("12", "specifications", BLUE), ("8", "sealed, never opened", RED),
             ("28", "tests passing", GREEN), ("0", "third-party packages", VIOLET)]
    for i, (v, lab, c) in enumerate(stats):
        x = M + i * 2730000
        out += shape(x, 3550000, 2530000, 1000000, preset="roundRect", fill=PAPER, line=CLOUD,
                     adj='<a:gd name="adj" fmla="val 10000"/>')
        out += text(x + 260000, 3680000, 2000000, 450000, [(v, 26, c, True)])
        out += text(x + 260000, 4180000, 2200000, 250000, [(lab.upper(), 9, MUTE, True)])
    out += shape(M, 4800000, CONTENT_W, 700000, preset="roundRect", fill=NAVY,
                 lines=[("One command runs all of it:      python3 start.py --all", 16, WHITE, True)],
                 adj='<a:gd name="adj" fmla="val 12000"/>')
    out += footer(7)
    return out


def slide8() -> str:
    out = header("Does it actually work? One real run",
                 "12 builds · real coding agent writes Python · code executed · failures fed back")
    # bar chart
    base_y = 3850000
    max_h = 1700000
    data = [("original", 2, 3, BLUE), ("question-only", 3, 3, AMBER), ("counterexample", 3, 3, GREEN)]
    out += text(M, 1620000, 4000000, 250000, [("BUILDS MATCHING THE OWNER'S INTENT", 9.5, MUTE, True)])
    for i, (lab, val, total, colour) in enumerate(data):
        x = M + i * 1500000 + 150000
        out += shape(x, base_y - max_h, 760000, max_h, preset="rect", fill=CLOUD)
        hpx = int(max_h * val / total)
        out += shape(x, base_y - hpx, 760000, hpx, preset="rect", fill=colour)
        out += text(x - 120000, base_y - hpx - 330000, 1000000, 300000,
                    [(f"{val}/{total}", 15, colour, True)], align="ctr")
        out += text(x - 250000, base_y + 90000, 1260000, 300000, [(lab, 10, BODY, False)], align="ctr")
    out += shape(M, base_y, 4700000, 12000, fill=MUTE)

    # the separating case
    out += shape(5700000, 1580000, 5800000, 2650000, preset="roundRect", fill=PAPER, line=CLOUD,
                 adj='<a:gd name="adj" fmla="val 6000"/>')
    out += text(5950000, 1750000, 5400000, 300000, [("DEV-04 — THE CASE THAT SEPARATED", 10, INK, True)])
    rows = [("original", "got true", "intended false", RED, "✗"),
            ("question_only", "got false", "intended false", GREEN, "✓"),
            ("counterexample", "got false", "intended false", GREEN, "✓")]
    for i, (cond, got, intended, colour, mark) in enumerate(rows):
        yy = 2200000 + i * 560000
        out += shape(5950000, yy, 5300000, 480000, preset="roundRect", fill=WHITE, line=CLOUD,
                     adj='<a:gd name="adj" fmla="val 18000"/>')
        out += text(6150000, yy + 130000, 2200000, 300000, [(cond, 11, INK, True)])
        out += text(8350000, yy + 130000, 1700000, 300000, [(got, 10.5, BODY, False)])
        out += shape(10750000, yy + 100000, 320000, 280000, preset="ellipse", fill=colour,
                     lines=[(mark, 11, WHITE, True)])
    out += text(5950000, 3960000, 5300000, 250000,
                [("Same agent · same 3-attempt budget · same public feedback", 10, MUTE, False)])

    out += shape(M, 4500000, CONTENT_W, 800000, preset="roundRect", fill="FFF8EC", line=AMBER,
                 line_w=15875,
                 lines=[("Demonstrates the mechanism end to end — not a study result.", 13.5, AMBER, True),
                        ("Four development cases, one run each, stand-in owner answers. The final comparison is Week 9, on the eight sealed specifications.", 11, BODY, False)],
                 adj='<a:gd name="adj" fmla="val 10000"/>')
    out += footer(8)
    return out


def slide9() -> str:
    out = header("Issues encountered", "Seven items, their impact and current status")
    items = [
        ("Model retired mid-project", "first live call returned HTTP 404", "RESOLVED", GREEN),
        ("Seed disclosed its own ambiguity", "would have invalidated the control arm", "RESOLVED", GREEN),
        ("Development case overlaps a sealed case", "weakens test separation", "OPEN", AMBER),
        ("Rejection path was not exercised", "readings differed by construction", "RESOLVED", GREEN),
        ("Build stage used a stand-in adapter", "no code was being generated", "RESOLVED", GREEN),
        ("Sandboxed run produced 36 failures", "TLS transport error, not a result", "DOCUMENTED", BLUE),
        ("Intent-owner rulings outstanding", "6 facts unanswered, 1 case unscored", "OPEN", AMBER),
    ]
    for i, (title, cost, status, colour) in enumerate(items):
        col, row = i % 2, i // 2
        x = M + col * 5500000
        y = 1620000 + row * 740000
        out += shape(x, y, 5300000, 640000, preset="roundRect", fill=PAPER, line=CLOUD,
                     adj='<a:gd name="adj" fmla="val 12000"/>')
        out += shape(x, y, 40000, 640000, fill=colour)
        out += text(x + 230000, y + 110000, 3700000, 280000, [(title, 11.5, INK, True)])
        out += text(x + 230000, y + 390000, 3900000, 250000, [(cost, 9.5, MUTE, False)])
        out += chip(x + 4250000, y + 180000, 900000, 290000, status, colour, WHITE, 8.5)
    out += shape(M, 5500000, CONTENT_W, 620000, preset="roundRect", fill=NAVY,
                 lines=[("Every failure is retained in the run records with its request identifier and timestamp.", 14, WHITE, True)],
                 adj='<a:gd name="adj" fmla="val 14000"/>')
    out += footer(9)
    return out


def slide10() -> str:
    out = header("The work ahead", "Freeze, execute, interpret, defend")
    stages = [
        ("WEEK 8", "Freeze", "Lock prompts, cases, protocol,\nrunner, analysis plan. Tag it.", "You cannot tune a study\nwhile measuring it.", BLUE),
        ("WEEK 9", "Run it", "48 builds: 8 sealed specs ×\n3 conditions × 2 starts.", "This is where the answer\ncomes from.", VIOLET),
        ("WEEK 10", "D3", "Compare success and effort\nagainst the baseline.", "Must beat ASKING,\nnot beat NOTHING.", AMBER),
        ("WEEKS 11–13", "Report", "Package, reproduce,\nwrite, defend.", "Inherited work separated\nfrom my own.", GREEN),
    ]
    for i, (week, name, what, why, colour) in enumerate(stages):
        x = M + i * 2730000
        out += shape(x, 1600000, 2530000, 2500000, preset="roundRect", fill=WHITE, line=CLOUD,
                     adj='<a:gd name="adj" fmla="val 7000"/>')
        out += shape(x, 1600000, 2530000, 280000, fill=colour)
        out += text(x + 200000, 1655000, 2200000, 250000, [(week, 9.5, WHITE, True)])
        out += text(x + 200000, 2000000, 2200000, 350000, [(name, 17, INK, True)])
        out += text(x + 200000, 2450000, 2200000, 900000, [(l, 10.5, BODY, False) for l in what.split("\n")])
        out += text(x + 200000, 3450000, 2200000, 600000, [(l, 10, colour, True) for l in why.split("\n")])
        if i < 3:
            out += arrow_r(x + 2560000, 2700000, 140000, colour=MUTE)
    out += shape(M, 4330000, 6900000, 1120000, preset="roundRect", fill=PAPER, line=CLOUD,
                 adj='<a:gd name="adj" fmla="val 8000"/>')
    out += text(M + 300000, 4470000, 6400000, 280000, [("FOUR CONTROLS STILL OPEN BEFORE WEEK 9", 10, INK, True)])
    out += text(M + 300000, 4790000, 6500000, 600000,
                [("time and token caps  ·  randomized condition order", 11, BODY, False),
                 ("sealed tests wired into scoring  ·  the owner's actual rulings", 11, BODY, False)])
    out += shape(M + 7200000, 4330000, 3600000, 1120000, preset="roundRect", fill="FFF8EC",
                 line=AMBER, line_w=15875, adj='<a:gd name="adj" fmla="val 8000"/>')
    out += text(M + 7450000, 4470000, 3200000, 280000, [("KEY RISK", 10, AMBER, True)])
    out += text(M + 7450000, 4790000, 3200000, 600000,
                [("The counterexample arm may match", 10.5, BODY, False),
                 ("the baseline. That remains a", 10.5, BODY, False),
                 ("reportable outcome.", 10.5, BODY, False)])
    out += footer(10)
    return out


def slide11() -> str:
    out = header("Scope, limits, and how to see it", "One command reproduces everything on this deck")
    out += shape(M, 1600000, 5200000, 1900000, preset="roundRect", fill="ECFBF4", line=GREEN,
                 line_w=15875, adj='<a:gd name="adj" fmla="val 7000"/>')
    out += text(M + 300000, 1740000, 4600000, 280000, [("WHAT THIS IS", 10, GREEN, True)])
    out += text(M + 300000, 2080000, 4700000, 1300000,
                [("Reservation rules in plain text —", 11.5, BODY, False),
                 ("dates, intervals, capacity.", 11.5, BODY, False),
                 ("One model provider. One coding-agent", 11.5, BODY, False),
                 ("adapter. A local command-line tool.", 11.5, BODY, False)])
    out += shape(M + 5600000, 1600000, 5200000, 1900000, preset="roundRect", fill="FEF0F0", line=RED,
                 line_w=15875, adj='<a:gd name="adj" fmla="val 7000"/>')
    out += text(M + 5900000, 1740000, 4600000, 280000, [("WHAT THIS IS NOT", 10, RED, True)])
    out += text(M + 5900000, 2080000, 4700000, 1300000,
                [("A general requirements platform.", 11.5, BODY, False),
                 ("No screenshots. No UI.", 11.5, BODY, False),
                 ("No other domains.", 11.5, BODY, False)])
    out += shape(M, 3700000, CONTENT_W, 640000, preset="roundRect", fill=NAVY,
                 lines=[("python3 start.py --all", 20, WHITE, True)],
                 adj='<a:gd name="adj" fmla="val 14000"/>')
    cues = [("“It finds the ambiguity”", "examples block:  a=free  b=fee"),
            ("“It refuses fake ambiguities”", "REJECT-01  identical_interpretations"),
            ("“All conditions treated identically”", "identical_budgets: true"),
            ("“Clarification changed the build”", "the DEV-04 rows")]
    for i, (say, point) in enumerate(cues):
        yy = 4550000 + (i // 2) * 480000
        x = M + (i % 2) * 5500000
        out += text(x, yy, 3000000, 300000, [(say, 10.5, INK, True)])
        out += text(x + 2800000, yy, 2600000, 300000, [(point, 10, BLUE, False)])
    out += text(M, 5700000, CONTENT_W, 400000, [("Thank you — questions.", 17, INK, True)], align="ctr")
    out += footer(11)
    return out


BUILDERS = [slide1, slide2, slide3, slide4, slide5, slide6, slide7, slide8, slide9, slide10, slide11]

# ------------------------------------------------------------------- package parts

CT = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>
<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>
<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>
<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>
{overrides}
</Types>"""

ROOT_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>
</Relationships>"""

PRES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>
<p:sldIdLst>{ids}</p:sldIdLst><p:sldSz cx="{w}" cy="{h}"/><p:notesSz cx="{h}" cy="{w}"/>
</p:presentation>"""

PRES_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>
{rels}
<Relationship Id="rId{theme}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="theme/theme1.xml"/>
</Relationships>"""

MASTER = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
<p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/></p:spTree></p:cSld>
<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>
<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>
</p:sldMaster>"""

MASTER_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/>
</Relationships>"""

LAYOUT = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" type="blank" preserve="1">
<p:cSld name="Blank"><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/></p:spTree></p:cSld>
<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>"""

LAYOUT_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/>
</Relationships>"""

SLIDE_RELS = LAYOUT_RELS.replace("slideMaster", "slideLayout").replace(
    "slideMasters/slideLayout1.xml", "slideLayouts/slideLayout1.xml")

THEME = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="SIP">
<a:themeElements>
<a:clrScheme name="SIP"><a:dk1><a:sysClr val="windowText" lastClr="000000"/></a:dk1>
<a:lt1><a:sysClr val="window" lastClr="FFFFFF"/></a:lt1><a:dk2><a:srgbClr val="16222E"/></a:dk2>
<a:lt2><a:srgbClr val="F4F7FB"/></a:lt2><a:accent1><a:srgbClr val="2F6FEB"/></a:accent1>
<a:accent2><a:srgbClr val="D97706"/></a:accent2><a:accent3><a:srgbClr val="0E9F6E"/></a:accent3>
<a:accent4><a:srgbClr val="7C3AED"/></a:accent4><a:accent5><a:srgbClr val="E02424"/></a:accent5>
<a:accent6><a:srgbClr val="0E7490"/></a:accent6><a:hlink><a:srgbClr val="2F6FEB"/></a:hlink>
<a:folHlink><a:srgbClr val="7C3AED"/></a:folHlink></a:clrScheme>
<a:fontScheme name="SIP"><a:majorFont><a:latin typeface="Helvetica Neue"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont>
<a:minorFont><a:latin typeface="Helvetica Neue"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont></a:fontScheme>
<a:fmtScheme name="SIP">
<a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>
<a:lnStyleLst><a:ln><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst>
<a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>
<a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst>
</a:fmtScheme></a:themeElements></a:theme>"""

SLIDE_WRAP = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
    '<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
    'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
    '<p:cSld><p:bg><p:bgPr><a:solidFill><a:srgbClr val="{bg}"/></a:solidFill>'
    '<a:effectLst/></p:bgPr></p:bg><p:spTree>'
    '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>'
    '{shapes}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>'
)


def build(out_path: Path) -> Path:
    n = len(BUILDERS)
    overrides = "\n".join(
        f'<Override PartName="/ppt/slides/slide{i+1}.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
        for i in range(n))
    ids = "".join(f'<p:sldId id="{256+i}" r:id="rId{i+2}"/>' for i in range(n))
    rels = "\n".join(
        f'<Relationship Id="rId{i+2}" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" '
        f'Target="slides/slide{i+1}.xml"/>' for i in range(n))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CT.format(overrides=overrides))
        z.writestr("_rels/.rels", ROOT_RELS)
        z.writestr("ppt/presentation.xml", PRES.format(ids=ids, w=W, h=H))
        z.writestr("ppt/_rels/presentation.xml.rels", PRES_RELS.format(rels=rels, theme=n + 2))
        z.writestr("ppt/slideMasters/slideMaster1.xml", MASTER)
        z.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", MASTER_RELS)
        z.writestr("ppt/slideLayouts/slideLayout1.xml", LAYOUT)
        z.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", LAYOUT_RELS)
        z.writestr("ppt/theme/theme1.xml", THEME)
        for i, builder in enumerate(BUILDERS):
            _sid[0] = 10
            bg = NAVY if i == 0 else WHITE
            z.writestr(f"ppt/slides/slide{i+1}.xml",
                       SLIDE_WRAP.format(bg=bg, shapes=builder()))
            z.writestr(f"ppt/slides/_rels/slide{i+1}.xml.rels", SLIDE_RELS)
    return out_path


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("-o", "--out", default=str(DEFAULT_OUT))
    args = ap.parse_args()
    path = build(Path(args.out))
    print(f"wrote {path} ({len(BUILDERS)} slides, {path.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
