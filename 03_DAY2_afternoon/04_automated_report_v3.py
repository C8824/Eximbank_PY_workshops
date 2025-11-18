# %% Imports
from pathlib import Path
from datetime import datetime
import pandas as pd
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
import os
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import output_day1, output_day2_morning, output_day2_afternoon
pd.set_option('future.no_silent_downcasting', True)


# %% Small helpers for Word fields (TOC, PAGE, NUMPAGES)
def _add_field_run(p, field_text: str):
    """
    Insert a complex Word field into paragraph p.
    Example: 'TOC \\o "1-3" \\h \\z \\u' or 'PAGE' or 'NUMPAGES'
    """
    r = p.add_run()
    fldChar_begin = OxmlElement("w:fldChar")
    fldChar_begin.set(qn("w:fldCharType"), "begin")
    r._r.append(fldChar_begin)

    instrText = OxmlElement("w:instrText")
    instrText.set(qn("xml:space"), "preserve")
    instrText.text = field_text
    r._r.append(instrText)

    fldChar_separate = OxmlElement("w:fldChar")
    fldChar_separate.set(qn("w:fldCharType"), "separate")
    r._r.append(fldChar_separate)

    # result placeholder
    p.add_run()

    fldChar_end = OxmlElement("w:fldChar")
    fldChar_end.set(qn("w:fldCharType"), "end")
    r._r.append(fldChar_end)

def add_page_x_of_y_footer(doc: Document):
    """Centered footer: 'Page X of Y'."""
    section = doc.sections[-1]
    footer = section.footer
    p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.clear() if hasattr(p, "clear") else None
    p.add_run("Page ")
    _add_field_run(p, "PAGE")
    p.add_run(" of ")
    _add_field_run(p, "NUMPAGES")

# %%
# Paths setup for data loading and outputs
input_path = Path(output_day2_morning + "01_univariate/binning_assessment/")
output_path = Path(output_day2_afternoon + "02_reports")
doc_out = output_path / "Univariate_report_v3.docx"

# Check if the output directory exists, if not create it
if not os.path.exists(output_path):
    os.makedirs(output_path)


# %%
# Load the main data
binning = pd.read_pickle(input_path / "binning_object.pkl")
df = pd.read_pickle(input_path / "df_train_post_binning.pkl")

drivers = list(binning.keys())

# %% Header info
title    = "Univariate Report"
subtitle = "Risk driver overview"
author   = "XXX"
org      = "Eximbank RO"

# %% Build overview (SD & Monotonic)
rows = []
for var, entry in binning.items():
    vi = entry.get("Variable information")
    sd = None
    mono = ""
    if isinstance(vi, pd.DataFrame) and {"CATEGORY", "VALUE"}.issubset(vi.columns):
        m = vi.set_index("CATEGORY")["VALUE"]
        try:
            sd = float(m.get("SD"))
        except (TypeError, ValueError):
            sd = None
        mono = str(m.get("MONOTONIC") or "")
    rows.append({"Variable": var, "SD": sd, "Monotonic": mono})

ov = pd.DataFrame(rows)
ov["SD_abs"] = ov["SD"].abs()
ov = ov.sort_values("SD_abs", ascending=False).drop(columns=["SD"])
ov_rounded = ov.copy()
ov_rounded["SD_abs"] = ov_rounded["SD_abs"].round(3)

# %% Create doc
output_path.mkdir(parents=True, exist_ok=True)
doc = Document()

# --- optional: margins (nice for printing)
for s in doc.sections:
    s.top_margin = Inches(0.8)
    s.bottom_margin = Inches(0.8)
    s.left_margin = Inches(0.8)
    s.right_margin = Inches(0.8)

# Document properties
core = doc.core_properties
core.title = title
core.author = author
core.comments = "Auto-generated univariate report (v3)."

# --- Cover
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.add_run(title + "\n").bold = True
doc.add_paragraph(subtitle).alignment = WD_ALIGN_PARAGRAPH.CENTER
doc.add_paragraph(f"author: {author} | {org}").alignment = WD_ALIGN_PARAGRAPH.CENTER
doc.add_paragraph(f"Date: {datetime.now():%Y-%m-%d %H:%M}").alignment = WD_ALIGN_PARAGRAPH.CENTER

# Footer (Page X of Y)
add_page_x_of_y_footer(doc)

doc.add_page_break()

# --- Table of Contents (Word field)
doc.add_heading("Table of Contents", level=1)
p_toc = doc.add_paragraph()  # its own paragraph

fld = OxmlElement('w:fldSimple')
fld.set(qn('w:instr'), r'TOC \o "1-3" \h \z \u')  # levels 1–3, hyperlinks, hide tab leaders, use outline levels
p_toc._p.append(fld)

# placeholder run so Word has a place to render the TOC
r = OxmlElement('w:r')
t = OxmlElement('w:t')
t.text = ""
r.append(t)
fld.append(r)

doc.add_paragraph("Tip: In Word, press F9 to update the TOC.").italic = True
doc.add_page_break()

# --- 1. Executive Summary ---
doc.add_heading("1. Executive Summary", level=1)
para = doc.add_paragraph(
    "[EXEC_SUMMARY] Placeholder — brief goals, key takeaways, and context."
)
para.paragraph_format.space_after = Pt(12)

# --- 2. Variable Inventory ---
doc.add_heading("2. Variable Inventory", level=1)
doc.add_paragraph("Overview of the relevant risk drivers")

# Insert the overview as a table
df_show = ov_rounded.fillna("")
t = doc.add_table(rows=1, cols=len(df_show.columns))
t.style = "Light Grid Accent 1"
hdr = t.rows[0].cells
for j, col in enumerate(df_show.columns):
    hdr[j].text = str(col)
for _, row in df_show.iterrows():
    cells = t.add_row().cells
    for j, col in enumerate(df_show.columns):
        cells[j].text = str(row[col])

doc.add_page_break()

# --- 3. Univariate Results (Overview) ---
doc.add_heading("3. Univariate Results (Overview)", level=1)

for d in drivers:
    h = doc.add_heading(str(d), level=2)
    h.paragraph_format.space_after = Pt(6)

    entry = binning.get(d, {})
    df_det = None
    if isinstance(entry, dict):
        df_det = entry.get("Overview")

    if not isinstance(df_det, pd.DataFrame) or df_det.empty:
        doc.add_paragraph("No binning table found for this driver.")
        continue

    df_out = df_det.copy()

    # Drop SD if present
    if "SD" in df_out.columns:
        df_out = df_out.drop(columns=["SD"])

    # Round numerics to 3 dp (simple & consistent)
    for c in df_out.columns:
        coerced = pd.to_numeric(df_out[c], errors="coerce")
        m = coerced.notna()
        if m.any():
            df_out.loc[m, c] = coerced[m].round(3)
    df_out = df_out.fillna("")

    # Keep only requested columns in this order (hard-coded)
    preferred_cols = ["Bin", "Count", "Count (%)", "Event rate", "WoE"]
    keep = [c for c in preferred_cols if c in df_out.columns]
    if not keep:
        doc.add_paragraph("Requested columns not found.")
        continue
    df_out = df_out.loc[:, keep]

    # Table
    t2 = doc.add_table(rows=1, cols=len(df_out.columns))
    t2.style = "Light Grid Accent 1"
    for j, col in enumerate(df_out.columns):
        t2.rows[0].cells[j].text = str(col)
    for _, row in df_out.iterrows():
        cells = t2.add_row().cells
        for j, col in enumerate(df_out.columns):
            cells[j].text = str(row[col])

    # Plot
    h.paragraph_format.space_after = Pt(6)
    img_path = output_day2_afternoon + f"01_plots/histogram_count_with_DR_by_{d}.png"
    doc.add_picture(str(img_path), width=Inches(6))  # set width as you like
    cap = doc.add_paragraph(f"Figure: Count with DR")
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.runs[0].italic = True
    doc.tableofcontents = True 
    doc.tableofcontents(1).update()
# Save
doc.save(str(doc_out))
print("Saved:", doc_out.resolve())
