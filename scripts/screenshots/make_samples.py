#!/usr/bin/env python3
"""
Generates realistic but entirely fictional sample documents for Gander's
Play Store screenshots. Every company, person, address and figure here is
invented; nothing imitates a real organisation.

Outputs into ./out :
  Field Survey Report - Willowmere.docx    (formatted report)
  Willowmere Kickoff.pptx                  (deck)
"""
from pathlib import Path

OUT = Path(__file__).parent / "out"
OUT.mkdir(exist_ok=True)

# --------------------------------------------------------------------------
# DOCX: formatted report
# --------------------------------------------------------------------------
import docx
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Pt, RGBColor, Inches


def report_docx():
    path = OUT / "Field Survey Report - Willowmere.docx"
    d = docx.Document()

    normal = d.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(7)
    normal.paragraph_format.line_spacing = 1.15

    for name, size, color in (("Heading 1", 18, "1F3A5F"), ("Heading 2", 14, "1F3A5F"),
                              ("Heading 3", 12, "2E5A88")):
        st = d.styles[name]
        st.font.name = "Calibri"
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = RGBColor.from_string(color)

    t = d.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = t.add_run("Willowmere Wetland Restoration")
    run.bold = True
    run.font.size = Pt(24)
    run.font.color.rgb = RGBColor.from_string("1F3A5F")

    s = d.add_paragraph()
    s.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r2 = s.add_run("Phase 2 Field Survey Report  ·  Contract WM-2026-114")
    r2.font.size = Pt(12)
    r2.font.color.rgb = RGBColor.from_string("666666")

    s2 = d.add_paragraph()
    s2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r3 = s2.add_run("Harrowgate Field Services Ltd  —  issued 6 August 2026  —  Revision C")
    r3.font.size = Pt(10)
    r3.italic = True
    r3.font.color.rgb = RGBColor.from_string("888888")

    d.add_heading("1. Summary of findings", level=1)
    d.add_paragraph(
        "Phase 2 of the Willowmere restoration was surveyed over eleven working days "
        "between 14 and 29 July 2026. The survey covered 46.3 hectares of former "
        "grazing marsh east of Marrow Lane, together with the 1.9 km of reprofiled "
        "ditch that now carries water from the Brackenridge outfall into the new "
        "central lagoon. Conditions were dry throughout, which gave good access to "
        "the southern compartments but depressed the counts for amphibians and for "
        "several of the wetland plant indicators.")
    d.add_paragraph(
        "The headline result is that the scheme is meeting its hydrological targets "
        "ahead of programme. Water levels in compartments 3 and 4 held within the "
        "design envelope for the whole of the survey window despite an unusually dry "
        "July, and the reedbed transplanted in March has taken across roughly "
        "three-quarters of its planted area. Two matters need attention before the "
        "winter: the bank slumping at chainage 0+840, and the persistent silt load "
        "arriving from the northern culvert.")

    d.add_heading("Key points", level=2)
    for b in [
        "Reed establishment across compartments 1 to 4 is 74% against a Phase 2 target of 60%.",
        "Standing water was retained in all four compartments through a 19-day dry spell.",
        "Bank slumping over a 22 m length at chainage 0+840 needs regrading before October.",
        "Silt arriving from the northern culvert is running at roughly 2.4 times the modelled rate.",
        "Breeding waders were recorded in compartment 2 for the first time since works began.",
        "No non-native invasive species were found within the survey boundary.",
    ]:
        d.add_paragraph(b, style="List Bullet")

    d.add_heading("2. Method", level=1)
    d.add_paragraph(
        "Vegetation was recorded using 2 m × 2 m quadrats on a stratified random "
        "grid, with twelve quadrats in each compartment and a further eight along the "
        "ditch margin. Percentage cover was estimated by eye against a printed "
        "reference card and cross-checked by a second surveyor on one quadrat in "
        "five. Water levels were read from the six dipwells installed in Phase 1 and "
        "from the two new wells at the lagoon inlet and outlet.")
    d.add_paragraph(
        "Bird records follow the standard territory-mapping approach over four visits, "
        "two of them starting before 06:00. Invertebrate sampling used sweep netting "
        "on the drier margins and a pond net in open water, with specimens identified "
        "in the field and released. Photographs were taken from the nine fixed points "
        "established at the outset so that later surveys remain comparable.")

    d.add_heading("3. Vegetation results", level=1)
    d.add_paragraph(
        "Cover figures for the four compartments are set out below. The figure for "
        "compartment 4 is depressed by the bare ground left after the March "
        "regrading, and is expected to close the gap on the others during the next "
        "growing season.")

    table = d.add_table(rows=1, cols=6)
    table.style = "Light Grid Accent 1"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = table.rows[0].cells
    for i, h in enumerate(["Compartment", "Area (ha)", "Reed cover", "Open water",
                           "Bare ground", "Quadrats"]):
        hdr[i].text = h
        for p in hdr[i].paragraphs:
            for r in p.runs:
                r.bold = True
                r.font.size = Pt(10)
    data = [
        ("1 — North marsh", "11.4", "81%", "12%", "4%", "12"),
        ("2 — Central lagoon", "14.8", "76%", "19%", "3%", "12"),
        ("3 — South scrape", "9.7", "79%", "14%", "5%", "12"),
        ("4 — East regrade", "10.4", "58%", "9%", "28%", "12"),
        ("Ditch margin", "1.9", "63%", "22%", "11%", "8"),
    ]
    for row in data:
        cells = table.add_row().cells
        for i, v in enumerate(row):
            cells[i].text = v
            for p in cells[i].paragraphs:
                for r in p.runs:
                    r.font.size = Pt(10)

    d.add_paragraph()
    d.add_heading("4. Hydrology", level=1)
    d.add_paragraph(
        "The design intent was to hold water between 0.35 m and 0.70 m above datum in "
        "compartments 1 to 3 through the summer, drawing down gradually into September. "
        "Readings taken twice weekly show the range held between 0.41 m and 0.66 m "
        "across the survey window, which is comfortably inside the envelope and "
        "notably better than the equivalent period last year, when compartment 3 fell "
        "to 0.19 m and lost its standing water for nine days.")
    d.add_paragraph(
        "The one concern is sediment. Turbidity at the northern culvert averaged 118 "
        "NTU against a modelled 49 NTU, and the settlement pocket immediately "
        "downstream has already lost about a third of its designed capacity. Unless "
        "the pocket is cleared before the winter flows arrive, silt will begin to "
        "carry through into the lagoon and smother the reed rhizomes planted along "
        "the northern edge.")

    d.add_heading("5. Recommendations", level=1)
    for i, b in enumerate([
        "Regrade the slumped bank at chainage 0+840 to a 1:4 profile and reseed before the end of September.",
        "Clear the settlement pocket at the northern culvert and increase its capacity by roughly 40%.",
        "Retain the temporary stock fence around compartment 4 for one further season.",
        "Repeat the vegetation survey in late June 2027 so results are not skewed by another dry July.",
        "Add two dipwells at the eastern boundary, where the current network leaves a 400 m gap.",
    ], start=1):
        d.add_paragraph(b, style="List Number")

    d.add_heading("6. Limitations", level=1)
    d.add_paragraph(
        "This report covers the Phase 2 boundary only and does not assess the "
        "condition of the Phase 1 works upstream. The dry conditions during the "
        "survey window mean the amphibian and aquatic invertebrate counts should be "
        "treated as a minimum rather than a representative figure. Access to the "
        "north-eastern corner was restricted for two days by contractor works, and "
        "three quadrats there were recorded on the following visit instead.")

    d.save(path)
    print("DOCX ->", path.name)


# --------------------------------------------------------------------------
# PPTX: deck
# --------------------------------------------------------------------------
from pptx import Presentation
from pptx.dml.color import RGBColor as PRGB
from pptx.util import Emu, Inches as PIn, Pt as PPt
from pptx.enum.text import PP_ALIGN


def deck_pptx():
    path = OUT / "Willowmere Kickoff.pptx"
    prs = Presentation()
    prs.slide_width = PIn(13.333)
    prs.slide_height = PIn(7.5)
    blank = prs.slide_layouts[6]

    NAVY = PRGB(0x1F, 0x3A, 0x5F)
    TEAL = PRGB(0x2E, 0x8B, 0x84)
    SAND = PRGB(0xF6, 0xF1, 0xE6)
    GREY = PRGB(0x5A, 0x5A, 0x5A)

    def textbox(slide, l, t, w, h, text, size, bold=False, color=NAVY,
                align=PP_ALIGN.LEFT, font="Calibri"):
        tb = slide.shapes.add_textbox(PIn(l), PIn(t), PIn(w), PIn(h))
        tf = tb.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = align
        r = p.add_run()
        r.text = text
        r.font.size = PPt(size)
        r.font.bold = bold
        r.font.color.rgb = color
        r.font.name = font
        return tb

    def band(slide, l, t, w, h, color):
        from pptx.enum.shapes import MSO_SHAPE
        sh = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, PIn(l), PIn(t), PIn(w), PIn(h))
        sh.fill.solid()
        sh.fill.fore_color.rgb = color
        sh.line.fill.background()
        sh.shadow.inherit = False
        return sh

    # --- Slide 1: title
    s = prs.slides.add_slide(blank)
    band(s, 0, 0, 13.333, 7.5, SAND)
    band(s, 0, 0, 13.333, 1.55, NAVY)
    textbox(s, 0.85, 0.42, 11.5, 0.8, "HARROWGATE FIELD SERVICES", 15, True,
            PRGB(0xC8, 0xD8, 0xEA))
    textbox(s, 0.85, 2.15, 11.5, 1.4, "Willowmere Phase 3", 48, True, NAVY)
    textbox(s, 0.85, 3.25, 11.5, 0.9, "Project kickoff  ·  contract WM-2026-114",
            22, False, TEAL)
    band(s, 0.9, 4.25, 3.2, 0.06, TEAL)
    textbox(s, 0.85, 4.65, 11.5, 1.6,
            "46 hectares of restored grazing marsh, 1.9 km of reprofiled ditch, "
            "and a delivery window that closes on 31 March 2027.", 18, False, GREY)
    textbox(s, 0.85, 6.5, 11.5, 0.5,
            "6 August 2026   ·   Prepared for the Willowmere steering group",
            13, False, PRGB(0x8A, 0x8A, 0x8A))

    # --- Slide 2: agenda / content with bullets
    s = prs.slides.add_slide(blank)
    band(s, 0, 0, 13.333, 7.5, PRGB(0xFF, 0xFF, 0xFF))
    band(s, 0, 0, 0.28, 7.5, TEAL)
    textbox(s, 0.9, 0.55, 11.5, 0.9, "Where Phase 2 leaves us", 36, True, NAVY)
    band(s, 0.95, 1.5, 2.6, 0.05, TEAL)

    tb = s.shapes.add_textbox(PIn(0.9), PIn(1.9), PIn(6.4), PIn(4.9))
    tf = tb.text_frame
    tf.word_wrap = True
    points = [
        "Reed establishment reached 74%, against a 60% target",
        "Standing water held through a 19-day dry spell",
        "Breeding waders returned to compartment 2",
        "Silt from the northern culvert is 2.4× the modelled rate",
        "Bank slumping at chainage 0+840 needs regrading",
        "No invasive species found inside the boundary",
    ]
    for i, p_text in enumerate(points):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        r = p.add_run()
        r.text = "•  " + p_text
        r.font.size = PPt(19)
        r.font.color.rgb = PRGB(0x33, 0x33, 0x33)
        r.font.name = "Calibri"
        p.space_after = PPt(17)

    # stat cards
    cards = [("74%", "reed cover"), ("46.3 ha", "surveyed"), ("11", "survey days"),
             ("2.4×", "silt load")]
    for i, (big, small) in enumerate(cards):
        top = 1.95 + i * 1.22
        band(s, 7.9, top, 4.5, 1.05, PRGB(0xF1, 0xF5, 0xF9))
        band(s, 7.9, top, 0.09, 1.05, TEAL)
        textbox(s, 8.2, top + 0.08, 2.0, 0.6, big, 26, True, NAVY)
        textbox(s, 8.2, top + 0.58, 3.8, 0.4, small, 13, False, GREY)

    # --- Slide 3: milestones table-ish
    s = prs.slides.add_slide(blank)
    band(s, 0, 0, 13.333, 7.5, PRGB(0xFF, 0xFF, 0xFF))
    textbox(s, 0.9, 0.55, 11.5, 0.9, "Phase 3 milestones", 36, True, NAVY)
    band(s, 0.95, 1.5, 2.6, 0.05, TEAL)
    rows = [
        ("Sep 2026", "Bank regrade and reseed complete", "Site team"),
        ("Oct 2026", "Settlement pocket enlarged, silt trap in", "Contractor"),
        ("Dec 2026", "Winter water-level regime signed off", "Hydrology"),
        ("Feb 2027", "Eastern dipwell network extended", "Survey"),
        ("Mar 2027", "Phase 3 handover and final report", "All"),
    ]
    band(s, 0.9, 1.95, 11.5, 0.6, NAVY)
    textbox(s, 1.1, 2.05, 2.2, 0.4, "WHEN", 14, True, PRGB(0xFF, 0xFF, 0xFF))
    textbox(s, 3.5, 2.05, 6.5, 0.4, "MILESTONE", 14, True, PRGB(0xFF, 0xFF, 0xFF))
    textbox(s, 10.3, 2.05, 2.0, 0.4, "OWNER", 14, True, PRGB(0xFF, 0xFF, 0xFF))
    for i, (when, what, who) in enumerate(rows):
        top = 2.55 + i * 0.78
        if i % 2 == 0:
            band(s, 0.9, top, 11.5, 0.78, PRGB(0xF7, 0xF9, 0xFC))
        textbox(s, 1.1, top + 0.17, 2.2, 0.5, when, 16, True, TEAL)
        textbox(s, 3.5, top + 0.17, 6.6, 0.5, what, 16, False, PRGB(0x33, 0x33, 0x33))
        textbox(s, 10.3, top + 0.17, 2.2, 0.5, who, 16, False, GREY)

    prs.save(path)
    print("PPTX ->", path.name)


if __name__ == "__main__":
    report_docx()
    deck_pptx()
    for p in sorted(OUT.iterdir()):
        print(f"   {p.stat().st_size/1024:8.1f} KB  {p.name}")
