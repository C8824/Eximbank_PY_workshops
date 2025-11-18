# %% Imports
from pathlib import Path
from datetime import datetime
import pandas as pd
import os
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from pathlib import Path
pd.set_option('future.no_silent_downcasting', True)

# import paths
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import output_day1, output_day2_morning, output_day2_afternoon

# %%
# Paths setup for data loading and outputs
input_path = Path(output_day2_morning + "01_univariate/binning_assessment/")
output_path = Path(output_day2_afternoon + "02_reports")
doc_out = output_path / "Univariate_report_v2.docx"

# Check if the output directory exists, if not create it
if not os.path.exists(output_path):
    os.makedirs(output_path)

# %%
# Load the main data
binning = pd.read_pickle(input_path / "binning_object.pkl")
df = pd.read_pickle(input_path / "df_train_post_binning.pkl")

# List of risk drivers (dict keys)
drivers = list(binning.keys())

# %% 
# Header info
title    = "Univariate Report"
subtitle = "Risk driver overview"
author   = "XXX"
org      = "Eximbank RO"

# %%
rows = []
for var, entry in binning.items():
    vi = entry.get("Variable information")
    sd = None
    mono = ""
    if isinstance(vi, pd.DataFrame) and {"CATEGORY","VALUE"}.issubset(vi.columns):
        m = vi.set_index("CATEGORY")["VALUE"]
        # SD might be a string; coerce to float safely
        try:
            sd = float(m.get("SD"))
        except (TypeError, ValueError):
            sd = None
        mono = str(m.get("MONOTONIC") or "")
    rows.append({"Variable": var, "SD": sd, "Monotonic": mono})

ov = pd.DataFrame(rows)
# Tidy up
ov["SD_abs"] = ov["SD"].abs()
ov = ov.sort_values("SD_abs", ascending=False).drop(columns=["SD"])
ov_rounded = ov.copy()
ov_rounded["SD_abs"] = ov_rounded["SD_abs"].round(3)

# %% Helper functions
def add_table(doc: Document, df: pd.DataFrame, title: str | None = None, max_rows: int = 20):
    if df is None or df.empty:
        return
    df = df.head(max_rows).copy().fillna("")
    if title:
        doc.add_heading(title, level=2)
    t = doc.add_table(rows=1, cols=len(df.columns))
    t.style = "Light Grid Accent 1"
    for j, c in enumerate(df.columns):
        t.rows[0].cells[j].text = str(c)
    for _, row in df.iterrows():
        cells = t.add_row().cells
        for j, c in enumerate(df.columns):
            cells[j].text = str(row[c])





# %%
output_path.mkdir(parents=True, exist_ok=True)
doc = Document()

# Simple cover
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.add_run(title + "\n").bold = True
doc.add_paragraph(subtitle).alignment = WD_ALIGN_PARAGRAPH.CENTER
doc.add_paragraph(f"author: {author} | {org}").alignment = WD_ALIGN_PARAGRAPH.CENTER
doc.add_paragraph(f"Date: {datetime.now():%Y-%m-%d %H:%M}").alignment = WD_ALIGN_PARAGRAPH.CENTER
doc.add_page_break()

# --- 1. Executive Summary ---
doc.add_heading("1. Executive Summary", level=1)
doc.add_paragraph("[EXEC_SUMMARY] Placeholder — brief goals, key takeaways, and context.")

# --- 2. Variable Inventory ---
doc.add_heading("2. Variable Inventory", level=1)
doc.add_paragraph("Overview of the relevant risk drivers")

# Insert the overview as a table (inline, no helper)
df_show = ov_rounded.fillna("")
table = doc.add_table(rows=1, cols=len(df_show.columns))
table.style = "Light Grid Accent 1"

# header
hdr = table.rows[0].cells
for j, col in enumerate(df_show.columns):
    hdr[j].text = str(col)

# rows
for _, row in df_show.iterrows():
    cells = table.add_row().cells
    for j, col in enumerate(df_show.columns):
        cells[j].text = str(row[col])

# --- 3. Univariate Results (Overview) ---
doc.add_heading("3. Univariate Results (Overview)", level=1)
for d in drivers:
    h = doc.add_heading(str(d), level=2)
    h.paragraph_format.space_after = Pt(6)
    df = None
    entry = binning.get(d, {})
    if isinstance(entry, dict):
        df = entry.get("Overview")

    if not isinstance(df, pd.DataFrame) or df.empty:
        doc.add_paragraph("No binning table found for this driver.")
        continue


    df_out = df.copy()
    # 1) Drop SD column if present (case-insensitive)
    if "SD" in df_out.columns:
        df_out = df_out.drop(columns=["SD"])

    # Round numeric-like columns to 3 decimals (keep text as-is)
    for c in df_out.columns:
        coerced = pd.to_numeric(df_out[c], errors="coerce")
        mask = coerced.notna()
        if mask.any():
            df_out.loc[mask, c] = coerced[mask].round(3)
    df_out = df_out.fillna("")

    # Keep only selected columns
    preferred_cols = ["Bin", "Count", "Count (%)", "Event rate", "WoE"]
    # keep only those that exist, preserving order
    keep = [c for c in preferred_cols if c in df_out.columns]
    df_out = df_out.loc[:, keep]

    # Insert table (inline, no helper)
    table = doc.add_table(rows=1, cols=len(df_out.columns))
    table.style = "Light Grid Accent 1"

    # header
    hdr = table.rows[0].cells
    for j, col in enumerate(df_out.columns):
        hdr[j].text = str(col)

    # rows
    for _, row in df_out.iterrows():
        cells = table.add_row().cells
        for j, col in enumerate(df_out.columns):
            cells[j].text = str(row[col])

    # Add plot
    h.paragraph_format.space_after = Pt(6)
    img_path = output_day2_afternoon + f"01_plots/histogram_count_with_DR_by_{d}.png"
    doc.add_picture(str(img_path), width=Inches(6))  # set width as you like
    cap = doc.add_paragraph(f"Figure: Count with DR")
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.runs[0].italic = True


# Save
doc.save(str(doc_out))
print("Saved:", doc_out.resolve())

# %%
