"""Build a weekly PPTX from a plain-text deck source, reusing the Week 4 deck's theme.

Decks are written as text (`presentation/weekNN.deck.md`) so they diff and review like code, and
this script renders them to PowerPoint. The slide master, layouts and theme are copied from the
Week 4 deliverable deck, so every week looks like the same presentation.

    python3 presentation/build_deck.py week05        # one deck
    python3 presentation/build_deck.py --all         # every weekNN.deck.md present

Source format:

    # TITLE: Week 5 Deliverable Presentation
    Seed Interpretation Probe · CISC 699 Applied Research Project
    Caleb Okoh-Aihe · Week 5 checkpoint, November 28, 2026

    # SLIDE: What was built this week
    ## A heading inside the slide
    - a bullet
    plain paragraph text
    ---                      <- splits the slide into left and right columns
    ## Right column heading
    - another bullet

Five pages is the cap set for these weekly decks, and the builder refuses a sixth.
"""

import re
import shutil
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "Week 4 Deliverable Presentation.pptx"
MAX_SLIDES = 5

# Parts copied unchanged from the template: everything except the slides and what indexes them.
SHARED = ("ppt/slideMasters/slideMaster1.xml", "ppt/slideMasters/_rels/slideMaster1.xml.rels",
          "ppt/slideLayouts/slideLayout1.xml", "ppt/slideLayouts/_rels/slideLayout1.xml.rels",
          "ppt/slideLayouts/slideLayout2.xml", "ppt/slideLayouts/_rels/slideLayout2.xml.rels",
          "ppt/slideLayouts/slideLayout3.xml", "ppt/slideLayouts/_rels/slideLayout3.xml.rels",
          "ppt/theme/theme1.xml", "ppt/presProps.xml", "ppt/viewProps.xml",
          "ppt/tableStyles.xml")

XMLNS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
         'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
         'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"')
EMU = 12700                      # EMU per point
SLIDE_W, SLIDE_H = 12192000, 6858000


# ----------------------------------------------------------------- source parsing

def parse(text):
    """Parse a deck source into [{'kind', 'title', 'left', 'right'}] slides."""
    slides, slide, column = [], None, "left"
    for raw in text.splitlines():
        line = raw.rstrip()
        title = re.match(r"^# (TITLE|SLIDE):\s*(.*)$", line)
        if title:
            slide = {"kind": title.group(1).lower(), "title": title.group(2).strip(),
                     "left": [], "right": []}
            slides.append(slide)
            column = "left"
            continue
        if slide is None:
            continue
        if line.strip() == "---":
            column = "right"
            continue
        if not line.strip():
            continue
        if line.startswith("## "):
            slide[column].append(("heading", line[3:].strip()))
        elif line.startswith("- "):
            slide[column].append(("bullet", line[2:].strip()))
        else:
            slide[column].append(("para", line.strip()))
    return slides


# ------------------------------------------------------------------ xml fragments

def _run(text, size, *, bold=False, colour="tx1"):
    weight = ' b="1"' if bold else ""
    return (f'<a:r><a:rPr lang="en-US" sz="{size}"{weight} dirty="0">'
            f'<a:solidFill><a:schemeClr val="{colour}"/></a:solidFill></a:rPr>'
            f'<a:t>{escape(text)}</a:t></a:r>')


def _para(kind, text, *, size, colour):
    if kind == "heading":
        return (f'<a:p><a:pPr marL="0" indent="0"><a:spcBef><a:spcPts val="600"/></a:spcBef>'
                f'<a:spcAft><a:spcPts val="300"/></a:spcAft><a:buNone/></a:pPr>'
                f'{_run(text, size + 100, bold=True, colour="accent1")}</a:p>')
    if kind == "bullet":
        return (f'<a:p><a:pPr marL="216000" indent="-216000"><a:spcAft>'
                f'<a:spcPts val="500"/></a:spcAft><a:buChar char="•"/></a:pPr>'
                f'{_run(text, size, colour=colour)}</a:p>')
    return (f'<a:p><a:pPr marL="0" indent="0"><a:spcAft><a:spcPts val="700"/></a:spcAft>'
            f'<a:buNone/></a:pPr>{_run(text, size, colour=colour)}</a:p>')


def _textbox(shape_id, name, box, blocks, *, size, colour="tx1"):
    x, y, cx, cy = box
    body = "".join(_para(kind, text, size=size, colour=colour) for kind, text in blocks)
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{shape_id}" name="{name}"/>'
            f'<p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr>'
            f'<a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/><a:ln/></p:spPr>'
            f'<p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" rtlCol="0" '
            f'anchor="t" normAutofit="1"/><a:lstStyle/>{body}</p:txBody></p:sp>')


def _placeholder_title(shape_id, box, text, *, size, colour, anchor="ctr", bold=False):
    x, y, cx, cy = box
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{shape_id}" name="Title"/>'
            f'<p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr>'
            f'<p:nvPr><p:ph type="title" idx="100" hasCustomPrompt="1"/></p:nvPr></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/><a:ln/></p:spPr>'
            f'<p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" rtlCol="0" '
            f'anchor="{anchor}"/><a:lstStyle/>'
            f'<a:p><a:pPr marL="0" indent="0" algn="l"><a:buNone/></a:pPr>'
            f'{_run(text, size, bold=bold, colour=colour)}</a:p></p:txBody></p:sp>')


def _slide(shapes):
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            f'<p:sld {XMLNS}><p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/>'
            '<p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm>'
            '<a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/>'
            '<a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
            f'{"".join(shapes)}</p:spTree></p:cSld>'
            '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>')


def render_title_slide(slide):
    shapes = [_placeholder_title(2, (731520, 2103120, 8686800, 1463040), slide["title"],
                                 size=4400, colour="bg1", anchor="b", bold=True)]
    blocks = slide["left"] or slide["right"]
    shapes.append(_textbox(3, "Subtitle", (731520, 3749040, 8686800, 1280160),
                           [("para", text) for _, text in blocks], size=1800, colour="bg2"))
    return _slide(shapes)


def render_content_slide(slide):
    shapes = [_placeholder_title(2, (548640, 365760, 11064240, 777240), slide["title"], size=3200,
                                 colour="tx1")]
    top, height = 1417320, 4800600
    if slide["right"]:
        shapes.append(_textbox(3, "Left", (548640, top, 5303520, height), slide["left"], size=1500))
        shapes.append(_textbox(4, "Right", (6339840, top, 5303520, height), slide["right"],
                               size=1500))
    else:
        shapes.append(_textbox(3, "Body", (548640, top, 11064240, height), slide["left"], size=1600))
    return _slide(shapes)


def presentation_xml(count):
    ids = "".join(f'<p:sldId id="{256 + i}" r:id="rId{2 + i}"/>' for i in range(count))
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            f'<p:presentation {XMLNS} saveSubsetFonts="1" autoCompressPictures="0">'
            '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
            f'<p:sldIdLst>{ids}</p:sldIdLst>'
            f'<p:sldSz cx="{SLIDE_W}" cy="{SLIDE_H}"/>'
            '<p:notesSz cx="6858000" cy="12192000"/></p:presentation>')


def presentation_rels(count):
    rels = ['<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
            'relationships/slideMaster" Target="slideMasters/slideMaster1.xml"/>']
    rels += [f'<Relationship Id="rId{2 + i}" Type="http://schemas.openxmlformats.org/'
             f'officeDocument/2006/relationships/slide" Target="slides/slide{i + 1}.xml"/>'
             for i in range(count)]
    base = 2 + count
    for offset, (name, target) in enumerate((("theme", "theme/theme1.xml"),
                                             ("presProps", "presProps.xml"),
                                             ("viewProps", "viewProps.xml"),
                                             ("tableStyles", "tableStyles.xml"))):
        rels.append(f'<Relationship Id="rId{base + offset}" Type="http://schemas.openxmlformats.org'
                    f'/officeDocument/2006/relationships/{name}" Target="{target}"/>')
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'{"".join(rels)}</Relationships>')


def slide_rels(layout):
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
            f'relationships/slideLayout" Target="../slideLayouts/slideLayout{layout}.xml"/>'
            '</Relationships>')


ROOT_RELS = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
             '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
             '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
             'relationships/officeDocument" Target="ppt/presentation.xml"/>'
             '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/'
             'relationships/metadata/core-properties" Target="docProps/core.xml"/>'
             '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
             'relationships/extended-properties" Target="docProps/app.xml"/></Relationships>')


def core_properties(title):
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<cp:coreProperties '
            'xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/" '
            'xmlns:dcterms="http://purl.org/dc/terms/" '
            'xmlns:dcmitype="http://purl.org/dc/dcmitype/" '
            'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
            f'<dc:title>{escape(title)}</dc:title>'
            '<dc:creator>Caleb Okoh-Aihe</dc:creator>'
            '<cp:lastModifiedBy>Caleb Okoh-Aihe</cp:lastModifiedBy></cp:coreProperties>')


def app_properties(count):
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/'
            'extended-properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/'
            f'2006/docPropsVTypes"><Slides>{count}</Slides>'
            '<Application>Seed Interpretation Probe deck builder</Application></Properties>')


def content_types(count):
    prefix = "application/vnd.openxmlformats-officedocument"
    overrides = [f'<Override PartName="/ppt/presentation.xml" '
                 f'ContentType="{prefix}.presentationml.presentation.main+xml"/>',
                 f'<Override PartName="/ppt/slideMasters/slideMaster1.xml" '
                 f'ContentType="{prefix}.presentationml.slideMaster+xml"/>',
                 f'<Override PartName="/ppt/presProps.xml" '
                 f'ContentType="{prefix}.presentationml.presProps+xml"/>',
                 f'<Override PartName="/ppt/viewProps.xml" '
                 f'ContentType="{prefix}.presentationml.viewProps+xml"/>',
                 f'<Override PartName="/ppt/tableStyles.xml" '
                 f'ContentType="{prefix}.presentationml.tableStyles+xml"/>',
                 f'<Override PartName="/ppt/theme/theme1.xml" ContentType="{prefix}.theme+xml"/>',
                 '<Override PartName="/docProps/core.xml" ContentType="application/vnd.'
                 'openxmlformats-package.core-properties+xml"/>',
                 f'<Override PartName="/docProps/app.xml" ContentType="{prefix}.'
                 'extended-properties+xml"/>']
    overrides += [f'<Override PartName="/ppt/slideLayouts/slideLayout{i}.xml" '
                  f'ContentType="{prefix}.presentationml.slideLayout+xml"/>' for i in (1, 2, 3)]
    overrides += [f'<Override PartName="/ppt/slides/slide{i + 1}.xml" '
                  f'ContentType="{prefix}.presentationml.slide+xml"/>' for i in range(count)]
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.'
            'relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
            f'{"".join(overrides)}</Types>')


FOOTER = "Seed Interpretation Probe  \u00b7  Week 4"     # baked into the template's layout 3


def build(source_path, output_path, *, template=TEMPLATE, week=None):
    """Render one deck source to a .pptx. Returns the slide count."""
    slides = parse(Path(source_path).read_text())
    if not slides:
        raise ValueError(f"{source_path}: no slides found")
    if len(slides) > MAX_SLIDES:
        raise ValueError(f"{source_path}: {len(slides)} slides, the weekly cap is {MAX_SLIDES}")
    if slides[0]["kind"] != "title":
        raise ValueError(f"{source_path}: the first slide must be a '# TITLE:' slide")

    with zipfile.ZipFile(template) as source, zipfile.ZipFile(
            output_path, "w", zipfile.ZIP_DEFLATED) as deck:
        for part in SHARED:
            data = source.read(part)
            if week and part.endswith("slideLayout3.xml"):      # retarget the layout's footer
                data = data.replace(FOOTER.encode(),
                                    FOOTER.replace("Week 4", f"Week {week}").encode())
            deck.writestr(part, data)
        deck.writestr("[Content_Types].xml", content_types(len(slides)))
        deck.writestr("_rels/.rels", ROOT_RELS)
        deck.writestr("docProps/core.xml", core_properties(slides[0]["title"]))
        deck.writestr("docProps/app.xml", app_properties(len(slides)))
        deck.writestr("ppt/presentation.xml", presentation_xml(len(slides)))
        deck.writestr("ppt/_rels/presentation.xml.rels", presentation_rels(len(slides)))
        for index, slide in enumerate(slides, start=1):
            is_title = slide["kind"] == "title"
            xml = render_title_slide(slide) if is_title else render_content_slide(slide)
            deck.writestr(f"ppt/slides/slide{index}.xml", xml)
            deck.writestr(f"ppt/slides/_rels/slide{index}.xml.rels",
                          slide_rels(2 if is_title else 3))
    return len(slides)


def main(argv):
    targets = (sorted(HERE.glob("week*.deck.md")) if argv[:1] == ["--all"]
               else [HERE / f"{name}.deck.md" for name in argv])
    if not targets:
        print(__doc__)
        return 1
    for source in targets:
        week = source.name.split(".")[0]
        number = week.removeprefix("week").lstrip("0")
        output = HERE / f"Week {number} Deliverable Presentation.pptx"
        count = build(source, output, week=number)
        print(f"{output.name}: {count} slides from {source.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
