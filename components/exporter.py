"""PDF (fpdf2) and DOCX (python-docx) export."""

from __future__ import annotations

import io
import os
import re
from typing import Any, Dict, List, Optional, Tuple

from fpdf import FPDF

from templates.resume_template import (
    DEFAULT_SECTION_ORDER,
    ResumeSection,
    build_contact_block,
    build_sections,
    sections_to_plain_text,
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

MARGIN_MM = {"narrow": 10.0, "normal": 15.0, "wide": 20.0}
LINE_HEIGHT_MULT = {"Single": 1.0, "1.15": 1.15, "1.5": 1.3}
COLOR_SCHEMES = {
    "Classic Black": {"heading": (0, 0, 0), "body": (0, 0, 0)},
    "Navy Blue Headings": {"heading": (26, 35, 126), "body": (33, 37, 41)},
    "Dark Gray": {"heading": (33, 37, 41), "body": (51, 51, 51)},
}
MAX_PAGES = 2

# ---------------------------------------------------------------------------
# Text helpers
# ---------------------------------------------------------------------------

def _sanitize(text: str) -> str:
    if not text:
        return ""
    return text.encode("latin-1", errors="replace").decode("latin-1")


def _to_bullets(text: str) -> List[str]:
    if not text:
        return []
    lines = []
    for raw in text.split("\n"):
        raw = raw.strip()
        if raw:
            raw = re.sub(r"^[\*\-\u2022]\s*", "", raw)
            lines.append(raw)
    return lines

# ---------------------------------------------------------------------------
# File helpers (RESTORED)
# ---------------------------------------------------------------------------

def _safe_filename(full_name: str) -> str:
    parts = (full_name or "Resume").strip().split()
    if len(parts) >= 2:
        first = re.sub(r"[^\w\-]+", "", parts[0])
        last = re.sub(r"[^\w\-]+", "", parts[-1])
        if first and last:
            return f"{first}_{last}_Resume"

    base = re.sub(r"[^\w\-]+", "_", (full_name or "Resume").strip())
    return f"{base}_Resume"


def export_paths(full_name: str, out_dir: str) -> Tuple[str, str]:
    base = _safe_filename(full_name)
    os.makedirs(out_dir, exist_ok=True)
    return os.path.join(out_dir, f"{base}.pdf"), os.path.join(out_dir, f"{base}.docx")

# ---------------------------------------------------------------------------
# PDF renderer (FIXED PROPERLY)
# ---------------------------------------------------------------------------

def _render_pdf(
    pdf: FPDF,
    sections: List[ResumeSection],
    ff: str,
    bs: float,
    lh: float,
    colors: Dict[str, tuple],
    margin: float,
    start_y: float,
    template: str = "standard",
):
    blh = bs * 0.352778 * lh
    usable_width = max(20, pdf.w - 2 * margin)  # CRITICAL FIX

    TEMPLATE = {
        "standard": {"bullet": "* ", "indent": 4},
        "compact_ats": {"bullet": "- ", "indent": 0},
    }[template]

    def heading(txt):
        pdf.set_x(margin)
        pdf.set_font(ff, "B", bs + 0.5)
        pdf.set_text_color(*colors["heading"])

        pdf.multi_cell(usable_width, blh, _sanitize(txt.upper()))

        # 🔥 ADD THIS (divider line)
        y = pdf.get_y()
        pdf.set_draw_color(*colors["heading"])
        pdf.set_line_width(0.3)
        pdf.line(margin, y, pdf.w - margin, y)

        pdf.ln(blh * 0.3)  # spacing after line

    def body(txt):
        pdf.set_x(margin)
        pdf.set_font(ff, "", bs)
        pdf.multi_cell(usable_width, blh, _sanitize(txt))

    def bullet(txt):
        indent = TEMPLATE["indent"]
        width = max(20, usable_width - indent)

        pdf.set_x(margin + indent)
        pdf.multi_cell(width, blh * 0.9, _sanitize(TEMPLATE["bullet"] + txt))

    pdf.set_xy(margin, start_y)

    for sec in sections:
        if pdf.get_y() + blh * 3 > pdf.h - margin:
            pdf.add_page()
            pdf.set_xy(margin, margin)

        heading(sec.title)

        for line in sec.lines:
            if line.strip():
                body(line)

        for sub in sec.subsections:
            if sub.get("heading"):
                body(sub["heading"])
            if sub.get("meta"):
                body(sub["meta"])
            if sub.get("body"):
                for pt in _to_bullets(sub["body"]):
                    bullet(pt)
            if sub.get("link"):
                body(sub["link"])

# ---------------------------------------------------------------------------
# PDF builder
# ---------------------------------------------------------------------------

def build_pdf_bytes(resume_data: Dict[str, Any], options: Optional[Dict[str, Any]] = None) -> bytes:
    opts = options or {}

    bs = float(opts.get("font_size", 11))
    lh = LINE_HEIGHT_MULT.get(opts.get("line_spacing", "1.15"), 1.15)
    margin = MARGIN_MM.get(opts.get("margin", "normal"), 15.0)
    template = opts.get("template", "standard")

    contact = build_contact_block(resume_data)
    sections = build_sections(resume_data, opts.get("section_order") or DEFAULT_SECTION_ORDER)

    pdf = FPDF()
    pdf.set_margins(margin, margin, margin)
    pdf.add_page()

    usable_width = max(20, pdf.w - 2 * margin)
    blh = bs * 0.352778 * lh

    # Name
    pdf.set_font("Helvetica", "B", bs + 3)
    pdf.set_xy(margin, margin)
    pdf.multi_cell(usable_width, blh, _sanitize(resume_data.get("full_name", "Resume")), align="C")

    # Contact
    pdf.set_font("Helvetica", "", bs - 0.5)
    for line in contact[1:]:
        pdf.set_x(margin)
        pdf.multi_cell(usable_width, blh * 0.75, _sanitize(line), align="C")

    pdf.ln(2)

    _render_pdf(pdf, sections, "Helvetica", bs, lh, COLOR_SCHEMES["Classic Black"], margin, pdf.get_y(), template)

    return bytes(pdf.output(dest="S"))

# ---------------------------------------------------------------------------
# DOCX builder (unchanged stable)
# ---------------------------------------------------------------------------

def build_docx_bytes(resume_data: Dict[str, Any], options=None) -> bytes:
    from docx import Document

    doc = Document()
    doc.add_heading(resume_data.get("full_name", ""), 0)

    contact = build_contact_block(resume_data)
    for line in contact[1:]:
        doc.add_paragraph(line)

    sections = build_sections(resume_data, DEFAULT_SECTION_ORDER)

    for sec in sections:
        doc.add_heading(sec.title, level=1)
        for line in sec.lines:
            doc.add_paragraph(line)
        for sub in sec.subsections:
            if sub.get("heading"):
                doc.add_paragraph(sub["heading"])
            if sub.get("body"):
                doc.add_paragraph(sub["body"])

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()

# ---------------------------------------------------------------------------
# Preview
# ---------------------------------------------------------------------------

def preview_text(resume_data: Dict[str, Any], section_order=None) -> str:
    contact = build_contact_block(resume_data)
    sections = build_sections(resume_data, section_order or DEFAULT_SECTION_ORDER)
    return sections_to_plain_text(contact, sections)







# """PDF (fpdf2) and DOCX (python-docx) export."""

# from __future__ import annotations

# import io
# import os
# import re
# from typing import Any, Dict, List, Optional, Tuple

# from fpdf import FPDF

# from templates.resume_template import (
#     DEFAULT_SECTION_ORDER,
#     ResumeSection,
#     build_contact_block,
#     build_sections,
#     sections_to_plain_text,
# )

# # ---------------------------------------------------------------------------
# # Constants
# # ---------------------------------------------------------------------------

# MARGIN_MM = {"narrow": 10.0, "normal": 15.0, "wide": 20.0}
# LINE_HEIGHT_MULT = {"Single": 1.0, "1.15": 1.15, "1.5": 1.3}
# COLOR_SCHEMES = {
#     "Classic Black":      {"heading": (0,   0,   0),   "body": (0,   0,   0)},
#     "Navy Blue Headings": {"heading": (26,  35,  126),  "body": (33,  37,  41)},
#     "Dark Gray":          {"heading": (33,  37,  41),   "body": (51,  51,  51)},
# }
# MAX_PAGES = 2


# # ---------------------------------------------------------------------------
# # Text helpers
# # ---------------------------------------------------------------------------

# def _sanitize(text: str) -> str:
#     if not text:
#         return ""
#     replacements = {
#         "\u2022": "*",   "\u2023": "*",   "\u25aa": "*",
#         "\u2013": "-",   "\u2014": "-",   "\u2015": "-",
#         "\u2018": "'",   "\u2019": "'",   "\u201a": ",",
#         "\u201c": '"',   "\u201d": '"',   "\u201e": '"',
#         "\u2026": "...", "\u00a0": " ",   "\u00b7": "*",
#         "\u2212": "-",   "\u00e9": "e",   "\u00e8": "e",
#         "\u00ea": "e",   "\u00e0": "a",   "\u00e2": "a",
#         "\u00f6": "o",   "\u00fc": "u",   "\u00e4": "a",
#         "\u00f1": "n",
#     }
#     for ch, rep in replacements.items():
#         text = text.replace(ch, rep)
#     return text.encode("latin-1", errors="replace").decode("latin-1")


# def _to_bullets(text: str) -> List[str]:
#     """Convert a block of text into clean bullet point strings."""
#     if not text:
#         return []
#     lines = []
#     for raw in text.split("\n"):
#         raw = raw.strip()
#         if not raw:
#             continue
#         raw = re.sub(r"^[\*\-\u2022\u2023\u25aa]\s*", "", raw).strip()
#         if raw:
#             lines.append(raw)
#     # If single long blob, split on sentences
#     if len(lines) == 1 and len(lines[0]) > 120:
#         parts = re.split(r"\.\s+", lines[0])
#         lines = [p.strip().rstrip(".") for p in parts if p.strip()]
#     return lines


# def check_page_limit(
#     resume_data: Dict[str, Any],
#     options: Optional[Dict[str, Any]] = None,
# ) -> Optional[str]:
#     """Returns a warning string if content exceeds MAX_PAGES, else None."""
#     opts = options or {}
#     bs = float(opts.get("font_size", 11))
#     margin_mm = MARGIN_MM.get(opts.get("margin", "normal"), 15.0)
#     lh = LINE_HEIGHT_MULT.get(opts.get("line_spacing", "1.15"), 1.15)
#     usable_h = 297 - 2 * margin_mm - 20
#     line_h   = bs * 0.352778 * lh
#     lines_pp = max(1, int(usable_h / line_h))

#     plain = sections_to_plain_text(
#         build_contact_block(resume_data),
#         build_sections(resume_data, opts.get("section_order") or list(DEFAULT_SECTION_ORDER)),
#     )
#     total = sum(max(1, len(l) // 60) for l in plain.splitlines())
#     est = max(1, -(-total // lines_pp))

#     if est > MAX_PAGES:
#         return (
#             f"Your resume is estimated to span ~{est} pages. "
#             f"Please shorten descriptions or remove less relevant sections "
#             f"to keep it within {MAX_PAGES} pages."
#         )
#     return None


# # ---------------------------------------------------------------------------
# # File helpers
# # ---------------------------------------------------------------------------

# def _safe_filename(full_name: str) -> str:
#     parts = (full_name or "Resume").strip().split()
#     if len(parts) >= 2:
#         f = re.sub(r"[^\w\-]+", "", parts[0], flags=re.UNICODE)
#         l = re.sub(r"[^\w\-]+", "", parts[-1], flags=re.UNICODE)
#         if f and l:
#             return f"{f}_{l}_Resume"
#     base = re.sub(r"[^\w\-]+", "_", (full_name or "Resume").strip(), flags=re.UNICODE) or "Resume"
#     return f"{base}_Resume"


# def export_paths(full_name: str, out_dir: str) -> Tuple[str, str]:
#     base = _safe_filename(full_name)
#     os.makedirs(out_dir, exist_ok=True)
#     return os.path.join(out_dir, f"{base}.pdf"), os.path.join(out_dir, f"{base}.docx")


# # ---------------------------------------------------------------------------
# # Font registration
# # ---------------------------------------------------------------------------

# def _register_fonts(pdf: FPDF) -> Dict[str, str]:
#     windir = os.environ.get("WINDIR", r"C:\Windows")
#     fd = os.path.join(windir, "Fonts")
#     mapping: Dict[str, str] = {"Helvetica": "Helvetica", "Times New Roman": "Times"}
#     for name, fn in [("Arial", "arial.ttf"), ("Calibri", "calibri.ttf"), ("Georgia", "georgia.ttf")]:
#         path = os.path.join(fd, fn)
#         if os.path.isfile(path):
#             try:
#                 pdf.add_font(name, "",  path, uni=True)
#                 pdf.add_font(name, "B", path, uni=True)
#                 mapping[name] = name
#             except Exception:
#                 mapping[name] = "Helvetica"
#         else:
#             mapping[name] = "Helvetica"
#     return mapping


# # ---------------------------------------------------------------------------
# # PDF renderer
# # ---------------------------------------------------------------------------

# def _render_pdf(
#     pdf: FPDF,
#     sections: List[ResumeSection],
#     ff: str,
#     bs: float,
#     lh: float,
#     colors: Dict[str, tuple],
#     margin: float,
#     start_y: float,
#     template: str = "standard",
# ):
#     h_rgb = colors["heading"]
#     b_rgb = colors["body"]

#     blh = bs * 0.352778 * lh
#     usable_width = max(20, pdf.w - 2 * margin)  # 🔥 HARD FIX

#     TEMPLATE = {
#         "standard": {
#             "bullet": "* ",
#             "indent": 4,
#             "section_spacing": 0.4,
#             "item_spacing": 0.3,
#             "heading_size": bs + 0.5,
#         },
#         "compact_ats": {
#             "bullet": "- ",
#             "indent": 0,
#             "section_spacing": 0.2,
#             "item_spacing": 0.15,
#             "heading_size": bs,
#         },
#     }[template]

#     # ---------------- HEADING ----------------
#     def sec_heading(txt: str):
#         pdf.set_x(margin)
#         pdf.set_font(ff, "B", TEMPLATE["heading_size"])
#         pdf.set_text_color(*h_rgb)

#         pdf.multi_cell(usable_width, blh, _sanitize(txt.upper()))

#         y = pdf.get_y()
#         pdf.set_draw_color(*h_rgb)
#         pdf.set_line_width(0.15)
#         pdf.line(margin, y, pdf.w - margin, y)

#         pdf.ln(blh * TEMPLATE["section_spacing"])

#     # ---------------- BODY ----------------
#     def body_text(txt: str):
#         pdf.set_x(margin)
#         pdf.set_font(ff, "", bs)
#         pdf.set_text_color(*b_rgb)
#         pdf.multi_cell(usable_width, blh, _sanitize(txt))

#     # ---------------- SUBHEADING ----------------
#     def subheading(txt: str):
#         pdf.set_x(margin)
#         pdf.set_font(ff, "B", bs)
#         pdf.set_text_color(*b_rgb)
#         pdf.multi_cell(usable_width, blh, _sanitize(txt))

#     # ---------------- BULLET ----------------
#     def bullet_text(txt: str):
#         indent = TEMPLATE["indent"]

#         pdf.set_x(margin + indent)

#         width = max(20, usable_width - indent)

#         pdf.set_font(ff, "", bs)
#         pdf.set_text_color(*b_rgb)

#         pdf.multi_cell(
#             width,
#             blh * 0.9,
#             _sanitize(TEMPLATE["bullet"] + txt)
#         )

#     # ---------------- START ----------------
#     pdf.set_xy(margin, start_y)

#     for sec in sections:

#         # Safe page break
#         if pdf.get_y() + blh * 3 > (pdf.h - margin):
#             pdf.add_page()
#             pdf.set_xy(margin, margin)

#         sec_heading(sec.title)

#         # Lines
#         for line in sec.lines:
#             if line.strip():
#                 body_text(line)

#         # Subsections
#         for sub in sec.subsections:

#             ht = sub.get("heading", "")
#             mt = sub.get("meta", "")
#             bt = sub.get("body", "")
#             lk = sub.get("link", "")

#             if ht:
#                 subheading(ht)

#             if mt:
#                 body_text(mt)

#             if bt:
#                 for pt in _to_bullets(bt):
#                     bullet_text(pt)

#             if lk:
#                 body_text(lk)

#             pdf.ln(blh * TEMPLATE["item_spacing"])
# # ---------------------------------------------------------------------------
# # Public: PDF bytes
# # ---------------------------------------------------------------------------

# def build_pdf_bytes(
#     resume_data: Dict[str, Any],
#     options: Optional[Dict[str, Any]] = None,
# ) -> bytes:
#     opts      = options or {}
#     font_ui   = opts.get("font_family", "Helvetica")
#     bs        = float(opts.get("font_size", 11))
#     lh        = LINE_HEIGHT_MULT.get(opts.get("line_spacing", "1.15"), 1.15)
#     margin_mm = MARGIN_MM.get(opts.get("margin", "normal"), 15.0)
#     colors    = COLOR_SCHEMES.get(opts.get("color_scheme", "Classic Black"), COLOR_SCHEMES["Classic Black"])
#     sec_order = opts.get("section_order") or list(DEFAULT_SECTION_ORDER)

#     contact  = build_contact_block(resume_data)
#     sections = build_sections(resume_data, sec_order)

#     pdf = FPDF()
#     pdf.set_auto_page_break(auto=True, margin=margin_mm)
#     pdf.set_margins(margin_mm, margin_mm, margin_mm)
#     pdf.add_page()

#     reg = _register_fonts(pdf)
#     ff  = reg.get(font_ui, "Helvetica")

#     blh = bs * 0.352778 * lh

#     # Name
#     pdf.set_font(ff, "B", bs + 3)
#     pdf.set_text_color(*colors["body"])
#     pdf.set_xy(margin_mm, margin_mm)
#     pdf.multi_cell(0, bs * 0.352778 * 1.25,
#                    _sanitize(resume_data.get("full_name", "Resume")),
#                    align="C", new_x="LMARGIN", new_y="NEXT")

#     # Contact
#     pdf.set_font(ff, "", bs - 0.5)
#     for line in contact[1:]:
#         pdf.multi_cell(0, blh * 0.75, _sanitize(line),
#                        align="C", new_x="LMARGIN", new_y="NEXT")

#     pdf.ln(blh*0.75)
#     template = options.get("template", "standard") if options else "standard"
#     _render_pdf(
#     pdf,
#     sections,
#     ff,
#     bs,
#     lh,
#     colors,
#     margin_mm,
#     pdf.get_y(),
#     template=template,
# )

#     out = pdf.output(dest="S")
#     return out.encode("latin-1", errors="replace") if isinstance(out, str) else bytes(out)


# # ---------------------------------------------------------------------------
# # Public: DOCX bytes
# # ---------------------------------------------------------------------------

# def build_docx_bytes(
#     resume_data: Dict[str, Any],
#     options: Optional[Dict[str, Any]] = None,
# ) -> bytes:
#     from docx import Document
#     from docx.enum.text import WD_LINE_SPACING
#     from docx.shared import Inches, Pt

#     opts      = options or {}
#     font_name = opts.get("font_family", "Helvetica")
#     doc_font  = "Arial" if font_name == "Helvetica" else font_name
#     bs        = float(opts.get("font_size", 11))
#     line_key  = opts.get("line_spacing", "1.15")
#     inch_m    = {"narrow": 0.5, "normal": 0.75, "wide": 1.0}.get(opts.get("margin", "normal"), 0.75)
#     colors    = COLOR_SCHEMES.get(opts.get("color_scheme", "Classic Black"), COLOR_SCHEMES["Classic Black"])
#     sec_order = opts.get("section_order") or list(DEFAULT_SECTION_ORDER)

#     doc = Document()
#     for s in doc.sections:
#         s.left_margin = s.right_margin = s.top_margin = s.bottom_margin = Inches(inch_m)

#     def sp(p):
#         p.paragraph_format.space_before = Pt(0)
#         p.paragraph_format.space_after  = Pt(2)
#         if line_key == "Single":
#             p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
#         elif line_key == "1.5":
#             p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
#         else:
#             p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
#             p.paragraph_format.line_spacing = 1.15

#     try:
#         from docx.shared import RGBColor
#         def rgb(t): return RGBColor(*t)
#     except Exception:
#         def rgb(_): return None

#     hc = rgb(colors["heading"])
#     bc = rgb(colors["body"])

#     contact  = build_contact_block(resume_data)
#     sections = build_sections(resume_data, sec_order)

#     def add_name(t):
#         p = doc.add_paragraph(); p.alignment = 1
#         r = p.add_run(t); r.bold = True
#         r.font.size = Pt(bs + 3); r.font.name = doc_font; sp(p)

#     def add_contact(t):
#         p = doc.add_paragraph(t); p.alignment = 1; sp(p)
#         for r in p.runs: r.font.size = Pt(bs - 0.5); r.font.name = doc_font

#     def add_heading(t):
#         p = doc.add_paragraph()
#         p.paragraph_format.space_before = Pt(5)
#         p.paragraph_format.space_after  = Pt(1)
#         r = p.add_run(t.upper()); r.bold = True
#         r.font.size = Pt(bs + 0.5); r.font.name = doc_font
#         if hc: r.font.color.rgb = hc; sp(p)

#     def add_body(t):
#         p = doc.add_paragraph(t); sp(p)
#         for r in p.runs:
#             r.font.size = Pt(bs); r.font.name = doc_font
#             if bc: r.font.color.rgb = bc

#     def add_bold(t):
#         p = doc.add_paragraph(); r = p.add_run(t)
#         r.bold = True; r.font.size = Pt(bs); r.font.name = doc_font; sp(p)

#     def add_bullet(t):
#         p = doc.add_paragraph(style="List Bullet"); r = p.add_run(t)
#         r.font.size = Pt(bs); r.font.name = doc_font
#         if bc: r.font.color.rgb = bc; sp(p)

#     add_name(resume_data.get("full_name", ""))
#     for line in contact[1:]:
#         add_contact(line)

#     def render(secs):
#         for sec in secs:
#             add_heading(sec.title)
#             for line in sec.lines:
#                 if line.strip(): add_body(line)
#             for sub in sec.subsections:
#                 if sub.get("heading"): add_bold(sub["heading"])
#                 if sub.get("meta"):    add_body(sub["meta"])
#                 if sub.get("body"):
#                     for pt in _to_bullets(sub["body"]): add_bullet(pt)
#                 if sub.get("link"):    add_body(sub["link"])

#     render(sections)

#     buf = io.BytesIO(); doc.save(buf); return buf.getvalue()


# # ---------------------------------------------------------------------------
# # Public: plain text preview
# # ---------------------------------------------------------------------------

# def preview_text(resume_data: Dict[str, Any], section_order: Optional[List[str]] = None) -> str:
#     order   = section_order or list(DEFAULT_SECTION_ORDER)
#     contact = build_contact_block(resume_data)
#     secs    = build_sections(resume_data, order)
#     return sections_to_plain_text(contact, secs)