# %% Imports
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from openpyxl import Workbook
from openpyxl.drawing.image import Image
import os
from pypalettes import load_cmap 
from matplotlib.ticker import PercentFormatter 
from pathlib import Path

# %%
# import paths
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import output_day1, output_day2_morning, output_day2_afternoon

# %%
# Load the data
file_data = output_day1 + "Final_sample.xlsx"
data = pd.read_excel(file_data)
output_path = output_day2_afternoon + "01_plots"

# Check if the output directory exists, if not create it
if not os.path.exists(output_path):
    os.makedirs(output_path)


# Option to print figures
close_figs = False

# %% Histogram of OCCUPATION
data_loan = data.copy()

plt.figure(figsize=(6, 4))  # Set figure size
data_loan["EMPLOYMENT_SECTOR"].value_counts().sort_index().plot(
    kind="bar",
    color="#28447d",  # custom color
    label="Count",  # Bar chart of category counts
)
plt.title("Histogram of employment sector")
plt.xlabel("Categories")
plt.ylabel("Frequency")
plt.legend(loc="upper right")  # Place legend in upper right corner
plt.xticks(rotation=0)  # Keep category labels horizontal
plt.tight_layout()  # Adjust layout to prevent overlap
plt.savefig(os.path.join(output_path, "histogram_employment_sector.png"))  # Save figure
if close_figs:
    plt.close()  # Close figure to free memory

# %% Barplot by Year and Employment status
# Extract the year from reference date
data_loan["YEAR"] = pd.to_datetime(data_loan["REFERENCE_DATE"]).dt.year

grouped = (
    data_loan.groupby(["YEAR", data["EDUCATION"]])
    .size()
    .unstack(fill_value=0)
    .sort_index()
)
n = len(grouped.columns)  # Number of categories
cmap = load_cmap(
    "Sunset2", cmap_type="discrete"
)  # load the color palette for discrete variable
colors = [cmap(i / n) for i in range(n)]  # Generate n colors

# Ensure all categories are present
grouped.plot(kind="bar", color=colors)  # defining colors using color palette
plt.xlabel("Year")
plt.ylabel("Count")
plt.title("Count of Education status categories by Year")
plt.legend(title="Education status", loc="upper right")
plt.tight_layout()
plt.savefig(os.path.join(output_path, "bar_education_by_year.png"))
if close_figs:
    plt.close()  # Close figure to free memory

# %% Stacked Barplot with Custom Legend
grouped.plot(
    kind="bar",
    stacked=True,  # Stacked bars
    color=colors,
    figsize=(10, 6),
)
plt.xlabel("Year")
plt.ylabel("Count")
plt.title("Count of Education status Categories by Year (Stacked)")
plt.legend(title="Education status", loc="upper right")  # Legend for stacked bars
plt.tight_layout()
plt.savefig(os.path.join(output_path, "stacked_bar_education_by_year.png"))
if close_figs:
    plt.close()  # Close figure to free memory

# %% Relative Frequency Barplot with Custom Legend
grouped_relative = grouped.div(
    grouped.sum(axis=1), axis=0
)  # Normalize counts to get relative frequencies
grouped_relative.plot(
    kind="bar",
    stacked=True,
    color=colors,
    figsize=(10, 6),  # Stacked bar of frequencies
)
plt.xlabel("Year")
plt.ylabel("Relative Frequency")
plt.title("Relative Frequency of Education status categories by Year")
plt.legend(title="Education status", loc="upper right")  # Legend for relative bars
plt.tight_layout()
plt.savefig(os.path.join(output_path, "relative_bar_education_by_year.png"))
if close_figs:
    plt.close()  # Close figure to free memory

# %% Default Rate Curve (Line Plot)
# Calculation of the DR mean for each year

avg_target_by_year = (
    data_loan.groupby(["YEAR"], as_index=False)["TARGET_12M"].mean().sort_values("YEAR")
)

plt.figure(figsize=(8, 6))
plt.plot(
    avg_target_by_year["YEAR"],
    avg_target_by_year["TARGET_12M"],
    color="#28447d",
    marker="o",
    linestyle="-",
)  # Line plot of default rate
plt.xlabel("Year")
plt.ylabel("Default Rate")
plt.title("Default Rate by Year")
plt.legend(["Default Rate"], loc="upper right")  # Legend for line
plt.xticks(avg_target_by_year["YEAR"])  # Show all years on x-axis
plt.grid(True)  # Add grid for readability
plt.gca().yaxis.set_major_formatter(
    PercentFormatter(xmax=1.0)
)  # set y-axis to % format
plt.tight_layout()
plt.savefig(os.path.join(output_path, "default_rate_curve.png"))
if close_figs:
    plt.close()  # Close figure to free memory

# %% Histogram with Two Y-Axes (Counts & Avg DR)
loans_by_year = data_loan.groupby("YEAR").size().sort_index()

avg_dr_by_year = (
    data_loan.groupby("YEAR")["TARGET_12M"].mean().reindex(loans_by_year.index)
)

plt.figure(figsize=(10, 8))
ax1 = loans_by_year.plot(
    kind="bar",
    color="#28447d",
    label="Number of loans",  # Bar chart for counts
)
ax1.set_xlabel("Year")
ax1.set_ylabel("Count of clients")
# Align the order of years

ax2 = ax1.twinx()  # Create a second y-axis
xpos = ax1.get_xticks()  # position of the center of the bar
ax2.plot(
    xpos,
    avg_dr_by_year.values,
    marker="o",
    color="#e3825a",
    linestyle="--",
    label="Avg default rate",  # Line for average default rate
)
ax2.set_xlim(ax1.get_xlim())
ax2.set_ylabel("Avg DR")
ax2.yaxis.set_major_formatter(PercentFormatter(xmax=1.0))  # set y-axis to % format
plt.title("Histogram of clients in each year with default rate line")
ax1.set_xlabel("Categories")
ax2.set_xlabel("Categories")
lines1, labels1 = ax1.get_legend_handles_labels()  # Get legend handles for bars
lines2, labels2 = ax2.get_legend_handles_labels()  # Get legend handles for line
lines = lines1 + lines2
labels = labels1 + labels2
plt.legend(lines, labels, loc="upper right")  # Combine legends and place in upper right
plt.xticks(rotation=0)
plt.tight_layout()
plt.savefig(os.path.join(output_path, "histogram_count_of_clients_with_DR.png"))
if close_figs:
    plt.close()  # Close figure to free memory


# %% Boxplot for loan amount by category
plt.figure(figsize=(8, 6))
box = data_loan.boxplot(
    column="LOAN_AMOUNT_ORIGINAL",
    by="EMPLOYMENT_SECTOR",
    grid=False,
    patch_artist=True,
    color="#28447d",
)  # Draw boxplot grouped by category
for line in box.get_lines():
    # set the color of median
    if list(box.get_lines()).index(line) % 6 == 4:
        line.set_color("#e3825a")
        line.set_linewidth(2)
plt.title("Loan Amount by Employment sector (Boxplot)")
plt.suptitle("")  # Remove default matplotlib boxplot title
plt.xlabel("Employment sector")
plt.ylabel("Loan Amount")
plt.tight_layout()
plt.savefig(os.path.join(output_path, "boxplot_amount_employment_sector.png"))
if close_figs:
    plt.close()  # Close figure to free memory

# %% Version without outliers

data_loan['LOAN_AMOUNT_ORIGINAL'] = np.where(
    data_loan['LOAN_AMOUNT_ORIGINAL'] > data_loan['LOAN_AMOUNT_ORIGINAL'].quantile(0.95),
    data_loan['LOAN_AMOUNT_ORIGINAL'].quantile(0.95),
    data_loan['LOAN_AMOUNT_ORIGINAL'],
)

plt.figure(figsize=(8, 6))
box = data_loan.boxplot(
    column="LOAN_AMOUNT_ORIGINAL",
    by="EMPLOYMENT_SECTOR",
    grid=False,
    patch_artist=True,
    color="#28447d",
)  # Draw boxplot grouped by category
for line in box.get_lines():
    # set the color of median
    if list(box.get_lines()).index(line) % 6 == 4:
        line.set_color("#e3825a")
        line.set_linewidth(2)
plt.title("Loan Amount by Employment sector (Boxplot)")
plt.suptitle("")  # Remove default matplotlib boxplot title
plt.xlabel("Employment sector")
plt.ylabel("Loan Amount")
plt.tight_layout()
plt.savefig(os.path.join(output_path, "boxplot_amount_employment_sector.png"))
if close_figs:
    plt.close()  # Close figure to free memory


# %% Heatmap for default rate by year and category
heatmap_data = (
    data_loan.groupby(["YEAR", "EDUCATION"])["TARGET_12M"].mean().unstack()
)  # Pivot table for heatmap
cmap = load_cmap(
    "Sunset2", cmap_type="continuous", reverse=True
)  # color palette for continuous variable
plt.figure(figsize=(8, 6))
plt.imshow(
    heatmap_data, aspect="auto", cmap=cmap, interpolation="nearest"
)  # Draw heatmap
plt.colorbar(label="Default Rate")  # Add colorbar for scale
plt.xticks(
    ticks=np.arange(len(heatmap_data.columns)),  # Set x-ticks for categories
    labels=heatmap_data.columns,  # Category labels
)
plt.yticks(
    ticks=np.arange(len(heatmap_data.index)),  # Set y-ticks for years
    labels=heatmap_data.index,  # Year labels
)
plt.xlabel("Education")
plt.ylabel("Year")
plt.title("Default Rate Heatmap by Year and Education")
plt.tight_layout()
plt.savefig(os.path.join(output_path, "heatmap_default_rate.png"))
if close_figs:
    plt.close()  # Close figure to free memory

# %% Save All Visualizations to Excel Workbook
wb = Workbook()
img_files = [
    "histogram_employment_sector.png",
    "bar_education_by_year.png",
    "stacked_bar_education_by_year.png",
    "relative_bar_education_by_year.png",
    "default_rate_curve.png",
    "histogram_count_of_clients_with_DR.png",
    "boxplot_amount_employment_sector.png",
    "heatmap_default_rate.png",
]
for img_file in img_files:
    ws = wb.create_sheet(
        title=img_file.replace(".png", "")[:30]
    )  # Create worksheet, truncate name to 30 chars
    img = Image(os.path.join(output_path, img_file))  # Load image from output path
    ws.add_image(img, "A1")  # Insert image at cell A1

if "Sheet" in wb.sheetnames:
    wb.remove(wb["Sheet"])  # Remove default sheet if present

wb.save(os.path.join(output_path, "Visualization.xlsx"))  # Save workbook to output path


# %%
# Load the data
read_path = output_day2_morning + "01_univariate/binning_assessment/"
data = pd.read_pickle(read_path + "df_train_post_binning.pkl")

# define the function
def plot_counts_and_dr_by_category(
    data: pd.DataFrame,
    category_col: str,
    target_col: str = "TARGET_12M",
    output_path: str = output_path,
    title_prefix: str = "Histogram of observations by",
):
    
    counts = data.groupby(category_col).size().rename("count")
    dr = data.groupby(category_col)[target_col].mean().rename("dr").reindex(counts.index)

    plt.figure(figsize=(10, 8))
    ax1 = counts.plot(kind="bar", color="#28447d", label="Number of loans") # Bar chart for counts
    ax1.set_xlabel(category_col)
    ax1.set_ylabel("Count")
    # Adjust the data so the x axis will be more readable
    labels = [str(x) if isinstance(x, str) else f"{x:.2f}" for x in counts.index]
    ax1.set_xticklabels(labels, rotation=0, ha="center")
    ax1.tick_params(axis="x", labelrotation=0)

    ax2 = ax1.twinx()
    xpos = ax1.get_xticks()
    ax2.plot(xpos, dr.values, marker="o", linestyle="--", color="#e3825a",
             label="Avg default rate") # Line for average default rate
    
    ax2.set_xlim(ax1.get_xlim())
    ax2.set_ylabel("Avg DR")
    ax2.yaxis.set_major_formatter(PercentFormatter(xmax=1.0)) # set y-axis to % format

    plt.title(f"{title_prefix} {category_col} with default rate line")
    ax1.set_xlabel("Categories")
    ax2.set_xlabel("Categories")

    lines1, labels1 = ax1.get_legend_handles_labels() # Get legend handles for bars
    lines2, labels2 = ax2.get_legend_handles_labels() # Get legend handles for line
    plt.legend(lines1 + lines2, labels1 + labels2, loc="upper right")
    plt.xticks(rotation=0)
    plt.tight_layout()
  
    base_name = str(category_col).removesuffix("_woe")
    fname = f"histogram_count_with_DR_by_{base_name}.png"
    out_file = os.path.join(output_path, fname)
    plt.savefig(out_file, dpi=120)
    plt.close()

category_cols = [c for c in data.columns if str(c).endswith("_woe")]
for col in category_cols:
    plot_counts_and_dr_by_category(
        data=data,
        category_col=col,
        target_col="TARGET_12M",
    )

# %% ASSIGNMENT
# Create a “Counts + Default Rate by Binned Numeric Feature” chart for LOAN_AMOUNT_ORIGINAL. The plot should show:
# -   bars = number of clients per bin, and
# -   a line = average TARGET_12M in each bin.

# Inputs
col = "LOAN_AMOUNT_ORIGINAL" 
target = "TARGET_12M"
q = 5 # Number of bins

# 1. Create bins, use data_loan data set
bin_col = f"{col}_q{q}" # Column name based on number of bins
# HINT: pd.qcut(..., q=q, duplicates="drop")

# 2. Aggregate - prepare values for the plot

# 3. Create plot

# 4 Cosmetics - add title, legend, format graph

# %%
