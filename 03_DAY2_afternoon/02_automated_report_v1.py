# %% Imports
from pathlib import Path
from datetime import datetime
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
import os
import sys
import pptx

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
doc_out = output_path / "Univariate_report_v1.docx"

# Header info (edit freely)
title    = "Univariate Report"
subtitle = "Section overview"
author   = "XXX"
org      = "Eximbank RO"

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
doc.add_heading("4. Variable Inventory", level=1)
doc.add_paragraph("[VARIABLE_INVENTORY] Placeholder — list/describe predictors to be analyzed.")

# --- 3. Univariate Results (Overview) ---
doc.add_heading("6. Univariate Results (Overview)", level=1)
doc.add_paragraph("[UNIVARIATE_RESULTS] Placeholder — top predictors, quick notes, flags.")

# Save
doc.save(str(doc_out))
print("Saved:", doc_out.resolve())
