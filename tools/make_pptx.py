"""Build the progress presentation as a real .pptx file.

Standard library only -- a .pptx is a zip of OOXML parts, so no third-party library is
needed. Content mirrors docs/presentation/P1_progress.md; the Mermaid diagrams are
rendered as plain-text flows so the deck stands alone.

Usage:  python3 tools/make_pptx.py [-o docs/presentation/P1_progress.pptx]
"""

from __future__ import annotations

import argparse
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "docs" / "presentation" / "P1_progress.pptx"

EMU_W, EMU_H = 12192000, 6858000  # 16:9

# ------------------------------------------------------------------ slide content
# (title, subtitle-or-None, [body lines])  -- a line starting with "  " is indented.

SLIDES: list[tuple[str, str | None, list[str]]] = [
    (
        "Seed Interpretation Probe",
        "Does showing a behavioral counterexample get you a better answer than just asking a question?",
        [
            "Caleb Okoh-Aihe",
            "CIS-699 Applied Projects in Computer Science",
            "",
            "Progress review — Weeks 1 through 7 of 13",
        ],
    ),
    (
        "The problem, in plain words",
        None,
        [
            "You write down what you want. Someone builds it. They build the wrong",
            "thing — and nobody made a mistake.",
            "",
            "The words were ambiguous, and the builder picked a reading you never considered.",
            "",
            "        “Bookings may not overlap.”",
            "",
            "Does a booking that ENDS at 10:00 collide with one that STARTS at 10:00?",
            "",
            "The sentence does not say. Both answers are reasonable English.",
            "Only one is what you meant.",
            "",
            "This project asks: is it better to ASK A QUESTION, or to SHOW THE BEHAVIOR",
            "that differs?",
        ],
    ),
    (
        "The example everything is built on",
        None,
        [
            "   Rule: “Bookings may not overlap”",
            "            |",
            "      +-----+-----+",
            "      |           |",
            "  Reading A    Reading B",
            "  half-open    closed",
            "  9:00–10:00   9:00–10:00",
            "  touching     touching",
            "  is fine      collides",
            "      |           |",
            "      +-----+-----+",
            "            |",
            "   Test input: 9–10 and 10–11",
            "            |",
            "      A says ACCEPT   /   B says REJECT",
            "",
            "Same rule. Same input. Different behavior.",
            "",
            "The two readings agree on every ordinary case. They disagree on exactly one",
            "input — and THAT INPUT IS THE COUNTEREXAMPLE.",
        ],
    ),
    (
        "The research question and the three conditions",
        None,
        [
            "Does showing behavioral counterexamples improve clarification quality and",
            "generated behavior, compared with ordinary clarification questions?",
            "",
            "Every specification is built three ways. Same agent, same budget, same",
            "feedback — only the seed differs.",
            "",
            "  ORIGINAL          the ambiguous text, unchanged",
            "                    control — nobody asked anything",
            "",
            "  QUESTION-ONLY     text + answers to plain questions",
            "                    THE BASELINE TO BEAT",
            "",
            "  COUNTEREXAMPLE    text + answers to the SAME questions, each shown with",
            "                    the input that separates the readings",
            "",
            "The only difference between the last two arms is the attachment.",
        ],
    ),
    (
        "How the system works, end to end",
        None,
        [
            "  Specification (ambiguous text)",
            "            |",
            "  Find the ambiguity — two readings, each tied to exact words in the text",
            "            |",
            "  Run both readings as real code over a grid of inputs",
            "            |",
            "      Do they disagree?",
            "        |            |",
            "       NO           YES, on one input",
            "        |            |",
            "   REJECTED     COUNTEREXAMPLE = the separating input",
            "   not a real          |",
            "   ambiguity     Ask the intent owner (max 3 interactions)",
            "                      |",
            "              answered? — no → carried as UNRESOLVED, no requirement invented",
            "                      |",
            "                     yes → Revised seed = original text + confirmed answers",
            "                      |                     and nothing else",
            "              Coding agent builds: fresh context, 3 attempts, disposable workspace",
            "                      |",
            "              Score against the WITHHELD boundary input",
        ],
    ),
    (
        "The states a build passes through",
        None,
        [
            "  FRESH CONTEXT  →  WORKSPACE CREATED  →  ATTEMPT 1 of 3",
            "                                              |",
            "                                      agent returns code",
            "                                              |",
            "                                       PUBLIC CHECKS",
            "                                        |         |",
            "                                  some failed   all passed",
            "                                        |         |",
            "                                   RETRY with   HIDDEN CHECK",
            "                                   feedback          |",
            "                                   (budget −1)    SCORED",
            "                                        |            |",
            "                                   EXHAUSTED →  RESET: workspace destroyed,",
            "                                                 nothing carried forward",
            "",
            "THE SPLIT THAT KEEPS IT HONEST:",
            "  Public checks = inputs where both readings AGREE. Safe to show the builder;",
            "  they reveal nothing. Identical for all three conditions.",
            "  Hidden check  = the one input where the readings DIFFER. Never shown. It is",
            "  the score.",
            "",
            "If the builder could see the hidden check, every condition would pass and the",
            "study would measure nothing.",
        ],
    ),
    (
        "What exists today (Weeks 1–7)",
        None,
        [
            "  W1 Frame      →  example + runnable environment",
            "  W2 D1         →  conditions, metrics, 48-build estimate",
            "  W3 Cases      →  12 specifications, 4 open / 8 sealed",
            "  W4 Generator  →  counterexamples + rejection of fake ones",
            "  W5 Owner      →  decision capture + seed export",
            "  W6 Tool       →  one entry point",
            "  W7 Runner     →  fair builds, real coding agent",
            "  ---------------------------------------------",
            "  W8 Freeze  →  W9 Final run  →  W10 D3  →  W11–13 Report",
            "",
            "Every week is its own branch, its own note, its own evidence.",
            "",
            "One command runs the whole thing:    python3 start.py --all",
            "",
            "Python standard library only. No installs. 28 tests. 12 specifications,",
            "8 of them sealed and never opened.",
        ],
    ),
    (
        "Does it actually work? One real run",
        None,
        [
            "12 builds against a REAL coding agent — it writes Python, the code is",
            "executed, failures are fed back, three attempts each.",
            "",
            "  DEV-01   all three conditions    →  all correct",
            "  DEV-02   all three conditions    →  all correct",
            "  DEV-03   unscored — the owner declined to answer",
            "",
            "  DEV-04   original          intended=false   got=true    ✗",
            "  DEV-04   question_only     intended=false   got=false   ✓",
            "  DEV-04   counterexample    intended=false   got=false   ✓",
            "",
            "Same agent. Same 3-attempt budget. Same public feedback.",
            "The unclarified seed built the WRONG boundary behavior; both clarified seeds",
            "built the right one.",
            "",
            "This is the machinery working — NOT a result. Four practice cases, one run",
            "each, stand-in owner answers. The real comparison is Week 9 on the eight",
            "sealed specifications.",
        ],
    ),
    (
        "The difficulties, honestly",
        None,
        [
            "1  The planned model had been RETIRED mid-project — first live call died,",
            "   HTTP 404. Failure kept in the log with its request id; moved to a current model.",
            "",
            "2  The first draft seed ANNOUNCED ITS OWN AMBIGUITY — it told the builder where",
            "   the gap was. Would have destroyed the control condition. Caught in review.",
            "",
            "3  A practice case REHEARSED one of the sealed cases. Flagged, not quietly",
            "   fixed — it is the owner's call.",
            "",
            "4  The rejection path was FAKE: the code always made two readings differ by",
            "   construction. Now readings are parsed from their own wording, so two",
            "   phrasings of one rule genuinely collapse and get rejected.",
            "",
            "5  The builder was a STUB, not a real agent. Real agent wired in; every call",
            "   logged with usage and request id.",
            "",
            "6  Running without network produced 36 failures and zero matches — that is a",
            "   TLS failure, not a finding.",
            "",
            "7  The owner's rulings are STILL OUTSTANDING — 6 facts unanswered, 1 of 4 cases",
            "   unscorable. Answers are simulated and stamped as such.",
            "",
            "A failure that is written down is evidence. A failure that is smoothed over is a lie.",
        ],
    ),
    (
        "The work ahead",
        None,
        [
            "  WEEK 8      FREEZE. Lock the prompts, cases, protocol, runner and analysis",
            "              plan. Tag a release. Stop building.",
            "              You cannot tune a study while measuring it.",
            "",
            "  WEEK 9      RUN THE REAL COMPARISON. 48 builds: 8 sealed specs × 3 conditions",
            "              × 2 starts, randomized order, failures kept.",
            "              This is where the answer comes from.",
            "",
            "  WEEK 10     D3. Compare behavioral success and clarification effort against",
            "              the question-only baseline.",
            "              An improvement must beat ASKING, not beat NOTHING.",
            "",
            "  WEEKS 11–13 Package, reproduce, report, defend.",
            "",
            "Four controls still open before Week 9: time and token caps per build;",
            "randomized condition order; wiring the sealed tests into scoring; and the",
            "owner's actual rulings.",
            "",
            "The honest risk: the counterexample arm may simply match the question-only arm.",
            "That is a publishable answer, and it will be reported as it lands.",
        ],
    ),
    (
        "Scope, limits, and how to see it",
        None,
        [
            "WHAT THIS IS:     reservation rules in plain text — dates, intervals, capacity.",
            "                  One model provider. One coding-agent adapter. A local tool.",
            "",
            "WHAT THIS IS NOT: a general requirements platform. No screenshots, no UI,",
            "                  no other domains.",
            "",
            "Reproduce everything in one command:      python3 start.py --all",
            "",
            "  “The tool finds the ambiguity”              →  examples block: a=free b=fee",
            "  “It refuses fake ambiguities”               →  REJECT-01 identical_interpretations",
            "  “All three conditions treated identically”  →  identical_budgets: true",
            "                                                 identical_public_feedback: true",
            "  “Clarification changed what got built”      →  the DEV-04 rows",
            "  “Nothing here is a final result yet”        →  the PRELIMINARY banner",
            "",
            "Thank you — questions.",
        ],
    ),
]

# ------------------------------------------------------------------- OOXML parts

CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>
<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>
<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>
<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>
{slide_overrides}
</Types>"""

ROOT_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="ppt/presentation.xml"/>
</Relationships>"""

PRESENTATION = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:presentation xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>
<p:sldIdLst>{slide_ids}</p:sldIdLst>
<p:sldSz cx="{w}" cy="{h}"/>
<p:notesSz cx="{h}" cy="{w}"/>
</p:presentation>"""

PRESENTATION_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>
{slide_rels}
<Relationship Id="rId{theme_id}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="theme/theme1.xml"/>
</Relationships>"""

SLIDE_MASTER = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldMaster xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">
<p:cSld><p:spTree>
<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
<p:grpSpPr/>
</p:spTree></p:cSld>
<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>
<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>
</p:sldMaster>"""

SLIDE_MASTER_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme" Target="../theme/theme1.xml"/>
</Relationships>"""

SLIDE_LAYOUT = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<p:sldLayout xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" type="blank" preserve="1">
<p:cSld name="Blank"><p:spTree>
<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>
<p:grpSpPr/>
</p:spTree></p:cSld>
<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>
</p:sldLayout>"""

SLIDE_LAYOUT_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster" Target="../slideMasters/slideMaster1.xml"/>
</Relationships>"""

SLIDE_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout" Target="../slideLayouts/slideLayout1.xml"/>
</Relationships>"""

THEME = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="SIP">
<a:themeElements>
<a:clrScheme name="SIP">
<a:dk1><a:sysClr val="windowText" lastClr="000000"/></a:dk1>
<a:lt1><a:sysClr val="window" lastClr="FFFFFF"/></a:lt1>
<a:dk2><a:srgbClr val="1F2933"/></a:dk2><a:lt2><a:srgbClr val="F5F7FA"/></a:lt2>
<a:accent1><a:srgbClr val="2F6FEB"/></a:accent1><a:accent2><a:srgbClr val="D97706"/></a:accent2>
<a:accent3><a:srgbClr val="059669"/></a:accent3><a:accent4><a:srgbClr val="7C3AED"/></a:accent4>
<a:accent5><a:srgbClr val="DC2626"/></a:accent5><a:accent6><a:srgbClr val="0891B2"/></a:accent6>
<a:hlink><a:srgbClr val="2F6FEB"/></a:hlink><a:folHlink><a:srgbClr val="7C3AED"/></a:folHlink>
</a:clrScheme>
<a:fontScheme name="SIP">
<a:majorFont><a:latin typeface="Helvetica Neue"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont>
<a:minorFont><a:latin typeface="Helvetica Neue"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont>
</a:fontScheme>
<a:fmtScheme name="SIP">
<a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>
<a:lnStyleLst><a:ln><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst>
<a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>
<a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst>
</a:fmtScheme>
</a:themeElements>
</a:theme>"""


def textbox(shape_id: int, name: str, x: int, y: int, cx: int, cy: int,
            paragraphs: list[tuple[str, int, bool, str]], monospace: bool = False) -> str:
    """One text box. paragraphs = (text, size_pt, bold, hex_colour)."""
    font = "Menlo" if monospace else "Helvetica Neue"
    body = []
    for text, size, bold, colour in paragraphs:
        runs = (
            f'<a:r><a:rPr lang="en-US" sz="{size * 100}" b="{1 if bold else 0}" dirty="0">'
            f'<a:solidFill><a:srgbClr val="{colour}"/></a:solidFill>'
            f'<a:latin typeface="{font}"/></a:rPr><a:t>{escape(text)}</a:t></a:r>'
            if text else ""
        )
        body.append(
            f'<a:p><a:pPr marL="0" indent="0"><a:lnSpc><a:spcPct val="105000"/></a:lnSpc>'
            f'<a:spcBef><a:spcPts val="200"/></a:spcBef></a:pPr>{runs}</a:p>'
        )
    return (
        f'<p:sp><p:nvSpPr><p:cNvPr id="{shape_id}" name="{name}"/>'
        f'<p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
        f'<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
        f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
        f'<p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0">'
        f'<a:normAutofit/></a:bodyPr><a:lstStyle/>{"".join(body)}</p:txBody></p:sp>'
    )


def slide_xml(index: int, title: str, subtitle: str | None, lines: list[str]) -> str:
    shapes = []
    is_title_slide = index == 0

    if is_title_slide:
        shapes.append(textbox(2, "Title", 838200, 1600200, 10515600, 1200000,
                              [(title, 44, True, "1F2933")]))
        if subtitle:
            shapes.append(textbox(3, "Subtitle", 838200, 2900000, 10515600, 900000,
                                  [(subtitle, 18, False, "2F6FEB")]))
        shapes.append(textbox(4, "Body", 838200, 4100000, 10515600, 1800000,
                              [(ln, 16, False, "3E4C59") for ln in lines]))
    else:
        shapes.append(textbox(2, "Title", 685800, 457200, 10820400, 700000,
                              [(title, 30, True, "1F2933")]))
        shapes.append(
            f'<p:sp><p:nvSpPr><p:cNvPr id="5" name="Rule"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="685800" y="1150000"/><a:ext cx="2200000" cy="36000"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
            f'<a:solidFill><a:srgbClr val="2F6FEB"/></a:solidFill></p:spPr>'
            f'<p:txBody><a:bodyPr/><a:lstStyle/><a:p/></p:txBody></p:sp>'
        )
        mono = any(ch in "|+→✗✓" for ln in lines for ch in ln)
        size = 13 if len(lines) > 18 else 14
        shapes.append(textbox(3, "Body", 685800, 1450000, 10820400, 4900000,
                              [(ln, size, ln.isupper() and len(ln) < 70, "3E4C59") for ln in lines],
                              monospace=mono))
        shapes.append(textbox(4, "Footer", 685800, 6350000, 10820400, 300000,
                              [(f"Seed Interpretation Probe  ·  Caleb Okoh-Aihe  ·  {index + 1} / 11",
                                10, False, "9AA5B1")]))

    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<p:sld xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main">'
        '<p:cSld><p:spTree>'
        '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
        '<p:grpSpPr/>'
        f'{"".join(shapes)}'
        '</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>'
    )


def build(out_path: Path) -> Path:
    n = len(SLIDES)
    overrides = "\n".join(
        f'<Override PartName="/ppt/slides/slide{i + 1}.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
        for i in range(n)
    )
    slide_ids = "".join(
        f'<p:sldId id="{256 + i}" r:id="rId{i + 2}"/>' for i in range(n)
    )
    slide_rels = "\n".join(
        f'<Relationship Id="rId{i + 2}" '
        'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide" '
        f'Target="slides/slide{i + 1}.xml"/>'
        for i in range(n)
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", CONTENT_TYPES.format(slide_overrides=overrides))
        z.writestr("_rels/.rels", ROOT_RELS)
        z.writestr("ppt/presentation.xml",
                   PRESENTATION.format(slide_ids=slide_ids, w=EMU_W, h=EMU_H))
        z.writestr("ppt/_rels/presentation.xml.rels",
                   PRESENTATION_RELS.format(slide_rels=slide_rels, theme_id=n + 2))
        z.writestr("ppt/slideMasters/slideMaster1.xml", SLIDE_MASTER)
        z.writestr("ppt/slideMasters/_rels/slideMaster1.xml.rels", SLIDE_MASTER_RELS)
        z.writestr("ppt/slideLayouts/slideLayout1.xml", SLIDE_LAYOUT)
        z.writestr("ppt/slideLayouts/_rels/slideLayout1.xml.rels", SLIDE_LAYOUT_RELS)
        z.writestr("ppt/theme/theme1.xml", THEME)
        for i, (title, subtitle, lines) in enumerate(SLIDES):
            z.writestr(f"ppt/slides/slide{i + 1}.xml", slide_xml(i, title, subtitle, lines))
            z.writestr(f"ppt/slides/_rels/slide{i + 1}.xml.rels", SLIDE_RELS)
    return out_path


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("-o", "--out", default=str(DEFAULT_OUT))
    args = ap.parse_args()
    path = build(Path(args.out))
    size = path.stat().st_size
    print(f"wrote {path} ({len(SLIDES)} slides, {size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
