# Solution for Assignment 1
# Loading Data
file_cc_data = input_path + "/CC_data.xlsx"
cc = pd.read_excel(file_cc_data)
# Validation
type(cc)
# Data Types
cc.dtypes
cc.columns
cc_columns = cc.columns.tolist()
# Column renaming
cc.rename(
    columns={
        "HIST_DATE": "REFERENCE_DATE",
        "CLIENT_CODE": "ID_CLIENT",
        "OCCUPATION_GROUP": "EMPLOYMENT_SECTOR",  
    },
    inplace=True,
)
# Counting
num_columns, num_observations = cc.shape


# %% ASSIGNMENT Visaualisation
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
data_loan[bin_col] = pd.qcut(data_loan[col], q=q, duplicates="drop").round(1)

# 2. Aggregate - prepare values for the plot
counts = data_loan.groupby(bin_col).size().rename("count")
dr = data_loan.groupby(bin_col)[target].mean().rename("dr").reindex(counts.index)

# 3. Create plot
plt.figure(figsize=(10, 7))
ax1 = counts.plot(kind="bar", color="#28447d", label="Count")
ax1.set_xlabel("Quantile bins")
ax1.set_ylabel("Count")

ax2 = ax1.twinx()
xpos = ax1.get_xticks()
ax2.plot(xpos, dr.values, marker="o", linestyle="--", color="#e3825a", label="12M DR")
ax2.set_ylabel("Default Rate")
ax2.yaxis.set_major_formatter(PercentFormatter(xmax=1.0))
ax2.set_xlim(ax1.get_xlim())

# 4 Cosmetics - add title, legend, format graph
plt.title(f"Counts & 12M DR by {col} quantiles")
lines1, labels1 = ax1.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
plt.legend(lines1 + lines2, labels1 + labels2, loc="upper right")
plt.xticks(rotation=0)
plt.tight_layout()
