# %% [markdown]
#  # PYTHON TRAINING - DATA PREPARATION
# %% [markdown]
# [Keyboard shortcuts for Windows](https://code.visualstudio.com/shortcuts/keyboard-shortcuts-windows.pdf)

# %% [markdown]
# ### Packages
# %% [markdown]
# <span style="font-family: Calibri; color:gold; font-size:1.5em;">
# NUMPY<br>
# </span>
#  <span style=" font-family: Calibri; font-size:1em;">
# - Python library used for working with arrays. <br>
# - It has functions for working in domain of linear algebra, Fourier transform, and matrices.<br>
#  </span>
#  <span style="font-family: Calibri; color:gold; font-size:1.5em;">
# PANDAS  <br>
# </span>
# <span style=" font-family: Calibri; font-size:1em;">
# - Python library used for data manipulation and analysis.   <br>
# - It has functions for analyzing, cleaning, exploring, and manipulating data. <br>
# </span>
#  <span style="font-family: Calibri; color:gold; font-size:1.5em;">
# MATH  <br>
# </span>
#   <span style="font-family: Calibri; font-size:1em;">
# - Python library that provides access to mathematical functions.<br>
# - It includes functions for basic math operations, trigonometry, logarithms, and more.<br>
#  </span>
#  <span style="font-family: Calibri; color:gold; font-size:1.5em;">
# MATPLOTLIB<br>
# </span>
# <span style=" font-family: Calibri; font-size:1em;">
# - Python library built for data visualization that lets you produce a wide variety of highly customizable charts and graphs.<br>
#  </span>
#  <span style="font-family: Calibri; color:gold; font-size:1.5em;">
# OS<br>
# </span>
# <span style=" font-family: Calibri; font-size:1em;">
# - Python library that enables to interact with the operating system.<br>
# - It includes functions for file handling and environment management.<br>
#  </span>
#  <span style="font-family: Calibri; color:gold; font-size:1.5em;">
# OPENPYXL<br>
# </span>
# <span style=" font-family: Calibri; font-size:1em;">
# - Python library used to read, write and modify Excel files.<br>
#  </span>

# %%
import pandas as pd
import matplotlib.pyplot as plt
import math
import numpy as np
from openpyxl import Workbook
from openpyxl.drawing.image import Image
from openpyxl.utils.dataframe import dataframe_to_rows
import os
from pathlib import Path
from sklearn.model_selection import train_test_split
import getpass

pd.options.display.float_format = "{:.2f}".format
# %% [markdown]
# ```python
# # application within the code:
# library.function()
# ```

# %% [markdown]
# ### Working Directory setup
# %%
# Current working directory
os.getcwd()

# %%
# Path setup
home = Path.home()  # getpass.getuser()
work_path = (
    '/Users/costinpicu/Library/Mobile Documents/com~apple~CloudDocs/training py/Eximbank_PY_workshops/01_DAY1_afternoon'
)
print(work_path)
# %%
# Change the working directory
os.chdir(work_path)
os.getcwd()

# %%
# Paths setup for data loading and outputs
input_path = work_path + "/Input_Data"
output_path = work_path + "/Output_Data"

# Check if the output directory exists, if not create it
if not os.path.exists(output_path):
    os.makedirs(output_path)
print(input_path)
print(output_path)
# %% [markdown]
# ### Data loading
# %%
# Load the main data
file_main_data = input_path + "/Main_data.xlsx"
data = pd.read_excel(file_main_data)

# %%
# Print the data
data.head(10)

# %% [markdown]
# ### Object Types

# %% [markdown]
# <span style="font-family: Calibri; color:gold; font-size:1.5em;">
# Series <br>
# </span>
# <span style=" font-family: Calibri; font-size:1em;">
# - One-dimensional array with axis labels.  <br>
# </span>
# <span style="font-family: Calibri; color:gold; font-size:1.5em;">
# Data Frame  <br>
# </span>
# <span style=" font-family: Calibri; font-size:1em;">
# - A Pandas Data Frame is a 2-dimensional data structure, like a 2-dimensional array, or a table with rows and columns. <br>
# </span>
# %% [markdown]
# ```python
# Application of object attributes and methods within the code:
# ObjectName.attribute
# ObjectName.methods()
# ```
# %% [markdown]
# ### Examples - attributes, methods

# %%
# Series
s = pd.Series([85, 90, 75, 60, np.nan, 99])
print(len(s))

# %%
# Attributes
print(f"Dtype: {s.dtype}")
print(f"Index: {s.index}")
print(f"Size: {s.size}")
print(f"Shape: {s.shape}")
print(f"Values: {s.values}")
print(f"Name: {s.name}")
print(f"Empty: {s.empty}")
print(f"Number of dimensions: {s.ndim}")

# %%
# Methods
print(s.mean())

# %%
# Defining a dictionary to map numerical grades to letter grades
s_map = {85: "B", 90: "A", 75: "C", 60: "D", 99: "A"}

# Applying the map to the series
s = s.map(s_map)
print(s)

# %%
# Renaming columns in the data
data.rename(columns={"HIST_DATE": "REFERENCE_DATE", "CLIENT_CODE": "ID_CLIENT"})

# %%
data.head(10)

# %%
data.rename(
    columns={"HIST_DATE": "REFERENCE_DATE", "CLIENT_CODE": "ID_CLIENT"}, inplace=True
)

# %%
data.head(3)

# %%
# Column names in a DataFrame are case-sensitive
data["REFERENCE_DATE"]

# This would give KeyError
# data["reference_date"]

# %%
# Columns in the dataset
columns = data.columns.tolist()

# %%
# Other option
columns = [col for col in data.columns]

# %%
# Extracitng columns related to client ID and loan ID
columns_id = [col for col in data.columns if "ID_" in col]
print(columns_id)

# %% [markdown]
# ### Initial Checks
# INITIAL CHECKS - Data Types

# %%
# Data types
data.dtypes

# %%
# Convert data to data frame
data["REFERENCE_DATE"] = pd.to_datetime(data["REFERENCE_DATE"]).dt.date


# %%
# Convert column to numeric values
data["BALANCE"] = pd.to_numeric(data["BALANCE"], errors="coerce")

# %%
# Other option (if not NaN values in the variable)
data["BALANCE"] = data["BALANCE"].astype(float)

# %%
# Number of rows and columns in Data Set
num_rows, num_columns = data.shape
print(f" Number of rows: {num_rows} \n Number of columns: {num_columns}")
# %% [markdown]
# ### Assignment 1: Handling Client Data

# %% [markdown]
# <span style = "font-family: Calibri; color:grey; font-size:1em;">
# Loading Data: Retrieve Client data from "CC_data.xlsx" to object in python named "cc".
#   <br>
# Validation: <br> - Ensure the data is in DataFrame format.
# <br>
# Data Types: <br> - Examine column data types and names of columns and store them to cc_columns.
# <br>
# Column Renaming: <br> - Change column names: 'HIST_DATE' to 'REFERENCE_DATE', 'OCCUPATION_GROUP' to 'EMPLOYMENT_SECTOR' and 'CLIENT_CODE' to 'ID_CLIENT'.
# <br>
# Counting: <br> - Determine the number of columns and observations.

# </span>
# %%
# Solution



# %% [markdown]
### Variables
# %% [markdown]
# ```python
# # Variables names - allowed in python:
#  variable123
#  variable_123 #(Python's naming convention known as PEP 8)
# # Variables names - not allowed in python:
#    123variable
#    variable 123
#    def #keyword
#    True #keyword
# help("keywords")
# Variables names - not recomended in python:
#   FirstName
#   FIRSTNAME
# ```

# %% [markdown]
### Selecting Data

# %% [markdown]
# ```python
# ## series = [0,1,2,3,4,5,6] ##
#
# #getting values from an object:
# series[indexer]
# dataframe.loc[row_indexer, column_indexer]
#
#
# series[label]
# dataframe[colname]
#
# # slicing ranges:
# series[:5]  #first five values from the series are selected
# series[-3:] #last three values from the series are selected
# series[::2] #every second values from the series is selected
#
# dataframe.iloc[:3] #first three rows from the data frame are selected
# dataframe.iloc[0:4,0:3] #first four rows and first three columns from the data frame are selected
# dataframe[['column1_name','column2_name']] #column1 and column2 are selected
# dataframe.iloc[2,2] #item in third row and third column is selected
# ```
# %%
# Extract selected columns (object type - series)
column1 = columns[0]
column1_4 = columns[0:4]
contract_data = data[column1_4]
contract_data.head()

# %%
# Delete columns
column_to_delete = ["PAYMENT_TO_INCOME"]
data = data.drop(column_to_delete, axis=1)

# %%
# Data for specific client
data["ID_CLIENT"] = data["ID_CLIENT"].astype(str)
selected_client = data[data["ID_CLIENT"] == "17554700198"][["REFERENCE_DATE", "DPD"]]
selected_client.sort_values(by="REFERENCE_DATE").tail(20)

# %%
# Clients which defaulted
cc[cc["TARGET"] == 1].drop_duplicates(subset="ID_CLIENT").head()

# %%
# Remove items (in datatype - list)
contract_info = ["ID_CLIENT", "REFERENCE_DATE", "PRODUCT_TYPE", "ORIGINATION_DATE"]
contract_info.remove("ORIGINATION_DATE")

# %%
# Determination of clients in scope
cc_scope = cc[
    (cc["REFERENCE_DATE"].dt.year >= 2016) & (cc["REFERENCE_DATE"].dt.year <= 2021)
]

# Alternative
cc_scope = cc[cc["REFERENCE_DATE"].dt.year.between(2016, 2021)]

# %% [markdown]
# ### Observations and missings
# %%
# Observations and missing values
var1 = ["INCOME_MONTHLY_NET"]
count_var1 = cc.shape[0]
nmiss_count_var1 = cc[var1].count()
miss_count_var1 = cc[var1].isna().sum()
missing_ratio_var1 = round(miss_count_var1 / count_var1 * 100, 1)
print(missing_ratio_var1)

# %%
# Missing observations - overview
missing_var1_obs = cc[cc["INCOME_MONTHLY_NET"].isna()][
    ["ID_CLIENT", "REFERENCE_DATE", "INCOME_MONTHLY_NET"]
].drop_duplicates(subset="ID_CLIENT")
missing_var1_obs.head(15)

# %%
# Different formats
print(count_var1, nmiss_count_var1, miss_count_var1)

# %%
print(f"Number of observations: {count_var1}\n"
      f"Number of non-missing observations: {nmiss_count_var1[0]}\n"
      f"Number of missing observations: {miss_count_var1[0]}")

# %% [markdown]
# ### Aggregations
# %%
# Basic Characteristics (one variable)

# Calculate basic statistics using describe()
basic_stats = cc[var1].describe()
basic_stats.head(10)

# %%
# Sum
sum_var1 = cc[var1].sum()
# Mean
mean_var1 = cc[var1].mean()
# Max
max_var1 = cc[var1].max()
# Min
min_var1 = cc[var1].min()
# Standard deviation
std_var1 = cc[var1].std()

# Quantiles
percentiles = [
    0.01,
    0.02,
    0.03,
    0.04,
    0.05,
    0.25,
    0.5,
    0.75,
    0.95,
    0.96,
    0.97,
    0.98,
    0.99,
]
quantiles_var1 = cc[var1].quantile(percentiles)

# Summary Table - Table creation
var1_summary = {
    "Count": count_var1,
    "Missings": miss_count_var1,
    "Miss_ratio": missing_ratio_var1,
    "Sum": sum_var1,
    "Mean": mean_var1,
    "Standard Deviation": std_var1,
    "Min": min_var1,
    "P01": quantiles_var1.loc[0.01, "INCOME_MONTHLY_NET"],
    "P02": quantiles_var1.loc[0.02, "INCOME_MONTHLY_NET"],
    "P03": quantiles_var1.loc[0.03, "INCOME_MONTHLY_NET"],
    "P04": quantiles_var1.loc[0.04, "INCOME_MONTHLY_NET"],
    "P05": quantiles_var1.loc[0.05, "INCOME_MONTHLY_NET"],
    "P25": quantiles_var1.loc[0.25, "INCOME_MONTHLY_NET"],
    "P50": quantiles_var1.loc[0.50, "INCOME_MONTHLY_NET"],
    "P75": quantiles_var1.loc[0.75, "INCOME_MONTHLY_NET"],
    "P95": quantiles_var1.loc[0.95, "INCOME_MONTHLY_NET"],
    "P96": quantiles_var1.loc[0.96, "INCOME_MONTHLY_NET"],
    "P97": quantiles_var1.loc[0.97, "INCOME_MONTHLY_NET"],
    "P98": quantiles_var1.loc[0.98, "INCOME_MONTHLY_NET"],
    "P99": quantiles_var1.loc[0.99, "INCOME_MONTHLY_NET"],
    "Max": max_var1,
}

# Create a DataFrame from the summary statistics
summary_table_var1 = pd.DataFrame(var1_summary)

# Transpose the DataFrame for a better view
summary_table_var1 = summary_table_var1.T

summary_table_var1.head(25)

# %% [markdown]
### Condition (Outliers)
# %% [markdown]
# ```python
# numpy.where(condition, x, y)
# ```
# **condition:** This is the condition that determines from which array the value will be taken (it should be a boolean array).
# <br>
# <br> **x:**  &nbsp; &nbsp; &nbsp; &nbsp; &nbsp; &nbsp;  &nbsp;  This is the array from which values are chosen when the condition is True.
# <br> **y:**  &nbsp; &nbsp;  &nbsp;  &nbsp;  &nbsp; &nbsp; &nbsp; This is the array from which values are chosen when the condition is False.
# %%
# Replace values lower than P05 with P05
cc[var1] = np.where(
    cc[var1] < quantiles_var1.loc[0.05, "INCOME_MONTHLY_NET"],
    quantiles_var1.loc[0.05, "INCOME_MONTHLY_NET"],
    cc[var1],
)

# Replace values greater than P95 with P95
cc[var1] = np.where(
    cc[var1] > quantiles_var1.loc[0.95, "INCOME_MONTHLY_NET"],
    quantiles_var1.loc[0.95, "INCOME_MONTHLY_NET"],
    cc[var1],
)

# %% [markdown]
### For cycle (DQ checks table)
# %% [markdown]
# ```python
# clients = ["ID1", "ID2", "ID3"]
# for ID in clients:
#  print(ID)
# ```
# %%
data.dtypes
contract_info = [
    "ID_CLIENT",
    "REFERENCE_DATE",
    "PRODUCT_TYPE",
    "ORIGINATION_DATE",
    "ID_LOAN",
]
non_numerical_vars = (
    data.select_dtypes(exclude=["number"]).columns.difference(contract_info).tolist()
)

# %%
# Extraxting numerical variables
# Example1
columns = data.columns
variables = [col for col in columns if col not in contract_info]
numerical_variables = [var for var in variables if var not in non_numerical_vars]

# %%
# Alternative
numerical_variables_ = data.select_dtypes(
    include=["int64", "float64", "int32", "float32"]
).columns

# %%
# Example2
for var in numerical_variables:
    data[var] = pd.to_numeric(data[var], errors="coerce")


# %% [markdown]
### TABLES - concatenate and merge

# %%
fin_table = pd.DataFrame(
    {
        "ID_CLIENT": ["1113", "1115", "1115", "1116"],
        "Year": ["2020", "2020", "2021", "2021"],
        "Fvar1": ["F13", "F15", "F15", "F16"],
        "Fvar2": ["F23", "F25", "F25", "F26"],
    },
    index=[1, 2, 3, 4],
)

qual_table1 = pd.DataFrame(
    {
        "ID_CLIENT": ["1111", "1112", "1115", "1116"],
        "Year": ["2020", "2020", "2020", "2021"],
        "QVar1": ["Q11", "Q12", "Q15", "Q16"],
        "QVar2": ["Q21", "Q22", "Q25", "Q26"],
    },
    index=[0, 1, 2, 3],
)

qual_table2 = pd.DataFrame(
    {
        "ID_CLIENT": ["1114", "1115", "1115", "1116"],
        "Year": ["2020", "2020", "2021", "2021"],
        "QVar1": ["Q14", "Q15", "Q16", "Q17"],
        "QVar2": ["Q24", "Q25", "Q26", "Q27"],
    },
    index=[4, 5, 6, 7],
)
# %%
qual_table2.head()

# %%
qual_table1.head()

# %%
fin_table.head()

# %%
pd.concat([qual_table1, qual_table2])

# %%
pd.concat([fin_table, qual_table2], axis=1)

# %%
pd.concat([qual_table1, fin_table], axis=1)

# %%
pd.concat([qual_table2, fin_table], axis=1, join="inner")

# %%
pd.merge(qual_table1, fin_table, on="ID_CLIENT")

# %%
pd.merge(qual_table1, fin_table, on=["ID_CLIENT", "Year"])

# %%
pd.merge(qual_table1, fin_table, how="left", on=["ID_CLIENT", "Year"])

# %%
pd.merge(qual_table1, fin_table, how="right", on=["ID_CLIENT", "Year"])

# %% [markdown]
# ### Data Quality checks table for data

# %%
# Example3
summary_tables_data = []  # To store individual summary tables

for var in numerical_variables:
    sum_var = data[var].sum()
    mean_var = data[var].mean()
    max_var = data[var].max()
    min_var = data[var].min()
    std_var = data[var].std()

    percentiles = [
        0.01,
        0.02,
        0.03,
        0.04,
        0.05,
        0.25,
        0.5,
        0.75,
        0.95,
        0.96,
        0.97,
        0.98,
        0.99,
    ]
    quantiles_var = data[var].quantile(percentiles)

    basic_stats = data[var].describe()

    count_var = len(data)
    miss_count_var = data[var].isna().sum()
    missing_ratio_var = round(miss_count_var / count_var * 100, 1)

    var_summary = {
        "Count": count_var,
        "Missings": miss_count_var,
        "Miss_ratio": missing_ratio_var,
        "Sum": sum_var,
        "Mean": mean_var,
        "Standard Deviation": std_var,
        "Min": min_var,
        "P01": quantiles_var.loc[0.01],
        "P02": quantiles_var.loc[0.02],
        "P03": quantiles_var.loc[0.03],
        "P04": quantiles_var.loc[0.04],
        "P05": quantiles_var.loc[0.05],
        "P25": quantiles_var.loc[0.25],
        "P50": quantiles_var.loc[0.50],
        "P75": quantiles_var.loc[0.75],
        "P95": quantiles_var.loc[0.95],
        "P96": quantiles_var.loc[0.96],
        "P97": quantiles_var.loc[0.97],
        "P98": quantiles_var.loc[0.98],
        "P99": quantiles_var.loc[0.99],
        "Max": max_var,
    }

    ## Create a DataFrame for each variable summary
    var_summary_table = pd.DataFrame(var_summary, index=[var])

    ## Transpose the DataFrame for a better view and add it to the list
    summary_tables_data.append(var_summary_table.T)

# %%
dq_checks_data = pd.concat(summary_tables_data, axis=1).transpose()
dq_checks_data.head(15)

# %%
# Create the excel file with Data Quality Checks
file_dq_checks = output_path + "/DQ_checks_data.xlsx"
dq_checks_data.to_excel(file_dq_checks, index=True)

# %% [markdown]
# Summary tables for categorical variables in cc data
categorical_columns = cc.select_dtypes(include=["object", "category"]).columns

# Example 4
summary_tables = []  # To store individual summary tables

for col in categorical_columns:
    counts = cc[col].value_counts(dropna=False)
    proportions = cc[col].value_counts(normalize=True, dropna=False)

    counts.index = counts.index.to_series().fillna("NaN")
    proportions.index = proportions.index.to_series().fillna("NaN")

    # Create a DataFrame for each variable summary
    var_overview_table = pd.DataFrame({"Count": counts, "Proportion": proportions})

    # Save name of the variable to each table
    var_overview_table["Variable"] = col

    # Add the dataframe to the list
    summary_tables.append(var_overview_table)

# %%
# Save all tables to one excel workbook
file_summary_tables = output_path + "/Summary_tables1.xlsx"

# Create empty workbook
wb = Workbook()
for table in summary_tables:

    # Create worksheet and name it based on Variable
    ws = wb.create_sheet(
        title=table["Variable"].iloc[0][:31]
    )  # Sheet names must be <= 31 characters

    # Drop the "Variable" column before writing
    table_to_write = table.drop(columns=["Variable"])

    # Write the DataFrame to the worksheet
    for r in dataframe_to_rows(table_to_write.reset_index(), index=False, header=True):
        ws.append(r)

# Remove default sheet if present
if "Sheet" in wb.sheetnames:
    wb.remove(wb["Sheet"])

# Save the workbook
wb.save(file_summary_tables)

# %%
# Alternative, more memory friendly option using ExcelWriter
summary_tables = {}

for col in categorical_columns:
    counts = cc[col].value_counts(dropna=False)
    proportions = cc[col].value_counts(normalize=True, dropna=False)

    counts.index = counts.index.to_series().fillna("NaN")
    proportions.index = proportions.index.to_series().fillna("NaN")

    var_overview_table = pd.DataFrame({
        "Count": counts,
        "Proportion": proportions
    })

    sheet_name = str(col)[:31]
    summary_tables[sheet_name] = var_overview_table.reset_index().rename(columns={"index": col})

excel_writer_file = output_path + "/Summary_tables2.xlsx"

with pd.ExcelWriter(excel_writer_file, engine="openpyxl") as writer:
    for sheet_name, df in summary_tables.items():
        df.to_excel(writer, sheet_name=sheet_name, index=False)

# %% [markdown]
# ### New variable definition

# %%
# Payment to income
data["PAYMENT_TO_INCOME"] = data["INSTALMENT_AMOUNT"] / data["INCOME_MONTHLY_NET"]

# INCOME2 = INCOME_MONTHLY_NET/AVERAGE NET WAGE (1200)
cc["INCOME2"] = cc["INCOME_MONTHLY_NET"] / 1200

# %%
# Boolean variables creation
cc["HAS_MORTGAGE"] = cc["HAS_MORTGAGE"].astype("Int64")

# %%
cc.head(10)

# %%
# Trend and average - aggregations

# %%
# Convert "REFERENCE_DATE" column to datetime if it's not already in datetime format
data["REFERENCE_DATE"] = pd.to_datetime(data["REFERENCE_DATE"])

# Sort the DataFrame by "ID_CLIENT" and "REFERENCE_DATE" columns (PK)
data = data.sort_values(by=["ID_CLIENT", "REFERENCE_DATE"])

# Calculate the difference in days between consecutive dates
data["DATE_DIFF"] = data.groupby("ID_CLIENT")["REFERENCE_DATE"].diff().dt.days.fillna(0)

# Assign a number to each continuous date series within "ID_CLIENT"
data["DUMMY"] = (data["DATE_DIFF"] > 31).cumsum()

# Calculate the 3-month average based on "ID_CLIENT" and "DUMMY" for "MACRO_UNEMPLOYMENT_IDX"
data["UNEMPLOYMENT_3M_AVG"] = (
    data.groupby(["ID_CLIENT", "DUMMY"])["MACRO_UNEMPLOYMENT_IDX"]
    .rolling(window=3, min_periods=1)
    .mean()
    .reset_index(level=[0, 1], drop=True)
)
data["UNEMPLOYMENT_6M_AVG"] = (
    data.groupby(["ID_CLIENT", "DUMMY"])["MACRO_UNEMPLOYMENT_IDX"]
    .rolling(window=6, min_periods=2)
    .mean()
    .reset_index(level=[0, 1], drop=True)
)
data["UNEMPLOYMENT_12M_AVG"] = (
    data.groupby(["ID_CLIENT", "DUMMY"])["MACRO_UNEMPLOYMENT_IDX"]
    .rolling(window=12, min_periods=4)
    .mean()
    .reset_index(level=[0, 1], drop=True)
)

# Calculate trend variables
data["UNEMPLOYMENT_3M_TREND"] = (
    data["UNEMPLOYMENT_3M_AVG"] / data["UNEMPLOYMENT_6M_AVG"]
)
data["UNEMPLOYMENT_6M_TREND"] = (
    data["UNEMPLOYMENT_3M_AVG"] / data["UNEMPLOYMENT_12M_AVG"]
)
data["UNEMPLOYMENT_12M_TREND"] = (
    data["UNEMPLOYMENT_6M_AVG"] / data["UNEMPLOYMENT_12M_AVG"]
)

# Calculate the 3-month average based on "ID_CLIENT" and "DUMMY" for "MACRO_INFLATION_IDX"
data["INFLATION_3M_AVG"] = (
    data.groupby(["ID_CLIENT", "DUMMY"])["MACRO_INFLATION_IDX"]
    .rolling(window=3, min_periods=1)
    .mean()
    .reset_index(level=[0, 1], drop=True)
)
data["INFLATION_6M_AVG"] = (
    data.groupby(["ID_CLIENT", "DUMMY"])["MACRO_INFLATION_IDX"]
    .rolling(window=6, min_periods=2)
    .mean()
    .reset_index(level=[0, 1], drop=True)
)
data["INFLATION_12M_AVG"] = (
    data.groupby(["ID_CLIENT", "DUMMY"])["MACRO_INFLATION_IDX"]
    .rolling(window=12, min_periods=4)
    .mean()
    .reset_index(level=[0, 1], drop=True)
)

# Calculate trend variables
data["INFLATION_3M_TREND"] = data["INFLATION_3M_AVG"] / data["INFLATION_6M_AVG"]
data["INFLATION_6M_TREND"] = data["INFLATION_3M_AVG"] / data["INFLATION_12M_AVG"]
data["INFLATION_12M_TREND"] = data["INFLATION_6M_AVG"] / data["INFLATION_12M_AVG"]

# %%
data.head(10)

# %% [markdown]
# ### Merge the MAIN and CC Data

# %%
# Define the columns to keep from each DataFrame
data_columns_to_keep = data.columns

# Exclude INCOME_MONTHLY_NET, because it is already in main data
cc_columns_to_keep = [col for col in cc.columns if col != "INCOME_MONTHLY_NET"]

pd.options.mode.copy_on_write = True

# Convert the variables of necessary
cc["REFERENCE_DATE"] = pd.to_datetime(cc["REFERENCE_DATE"])
data["REFERENCE_DATE"] = pd.to_datetime(data["REFERENCE_DATE"])
cc["ID_CLIENT"] = cc["ID_CLIENT"].astype(str)
data["ID_CLIENT"] = data["ID_CLIENT"].astype(str)


# %%
# Merge the DataFrames
merged_data = pd.merge(
    data[data_columns_to_keep],
    cc[cc_columns_to_keep],
    on=["ID_CLIENT", "REFERENCE_DATE", "ID_LOAN"],
    how="right",
)

# %%
# To check correctness of merging
print(
    "Number of rows in CC data:",
    len(cc),
    "\nNumber of rows in merged_data:",
    len(merged_data),
)

# %%
# To check observations after merge
rows_with_nan_target = merged_data[merged_data["TARGET"].isna()]
print(rows_with_nan_target)

# %% [markdown]
# ### Binning - basic example

# %%
# Define the bins and labels
bins = [-float("inf"), 0, 30, 90, 360, float("inf")]
labels = ["0", "0-30", "30-90", "90-360", "360+"]

# Create the 'DPD_bin' column using pd.cut() based on 'DPD'
merged_data["DPD_bin"] = pd.cut(merged_data["DPD"], bins=bins, labels=labels)

# %% [markdown]
# ### Pivot Tables

# %%
# Categorical Variables and Default Rate
cc.head()
cc_columns = cc.columns.tolist()

# %%
# Overall default rate
client_default = cc.groupby("ID_CLIENT")["TARGET"].max()
n_clients = client_default.shape[0]
n_defaulted = (client_default > 0).sum()
default_rate = n_defaulted / n_clients
print(default_rate)

# %%
# Create new variable
cc["YEAR"] = cc["REFERENCE_DATE"].dt.year

# %%
# To check unique values
unique_years = cc["YEAR"].unique()
print(unique_years)

# %%
# Create a pivot table to calculate the average income by year
client_year = cc.drop_duplicates(subset=["ID_CLIENT","YEAR"])

pivot_income_year = client_year.pivot_table(values="INCOME_MONTHLY_NET", index="YEAR", aggfunc="mean")

print(pivot_income_year)

# %%
# Create a pivot table to calculate the average by AREA
client_area = cc.drop_duplicates(subset=["ID_CLIENT"])

pivot_income_area = client_area.pivot_table(values="INCOME_MONTHLY_NET", index="AREA", aggfunc="mean")

print(pivot_income_area)

# %%
# Create a pivot table to calculate average income by year and area
client_area_year = (
     cc.drop_duplicates(subset=["ID_CLIENT","YEAR"])
)

pivot_income_area_year = client_area_year.pivot_table(
    values="INCOME_MONTHLY_NET", index=["AREA", "YEAR"], aggfunc="mean"
)

print(pivot_income_area_year)

# %% [markdown]
# ### Anonymous functions

# %% [markdown]
# An anonymous function in Python is a function without a name. It can be immediately invoked or stored in a variable.
# Anonymous functions in Python are also known as **lambda functions**.


# %% [markdown]
# ```python
# lambda parameter(s): expression #lambda - keyword
# ```

# %%
# Using filter to get only even numbers from a list:

numbers = [1, 2, 3, 4, 5, 6]
evens = list(filter(lambda x: x % 2 == 0, numbers))
print(evens)

# %%
# Alternatives
evens = [x for x in numbers if x % 2 == 0]
print(evens)

numbers = np.array([1, 2, 3, 4, 5, 6])
evens = numbers[numbers % 2 == 0]
print(evens)

# %%
# Another example of lambda function on dataframe - mapping credit score to PD
df = pd.DataFrame({"CUSTOMER_ID": [1, 2, 3, 4], "CREDIT_SCORE": [780, 690, 620, 540]})

df["PD"] = df["CREDIT_SCORE"].apply(
    lambda s: 0.01 if s >= 750 else 0.02 if s >= 680 else 0.05 if s >= 600 else 0.10
)

df.head()

# %% [markdown]
# ### Functions

# %% [markdown]
# ```python
# def my_function():
#  print("This is my own function created in Python.")
# my_function()
# ```

# %%
# Function - example 1
# Calculate variable TARGET_12M and add it to the data
def add_TARGET_12M(df):
    """
    Adds a 12-month forward-looking target indicator to the DataFrame.

    Args:
        df (pd.DataFrame): Input DataFrame containing at least the columns "ID_CLIENT","REFERENCE_DATE" and "TARGET"

    Returns:
        pd.DataFrame: A copy of the input DataFrame with an additional column:
            - "TARGET_12M": Indicator (0 or 1) if TARGET=1 occurs within 12 months after the reference date
    """
    # Sort by client and date
    df = df.sort_values(["ID_CLIENT", "REFERENCE_DATE"]).copy()

    # Initialize the TARGET_12M variable
    df["TARGET_12M"] = 0

    # Process each client
    for client_id, group in df.groupby("ID_CLIENT"):
        dates = group["REFERENCE_DATE"].values
        targets = group["TARGET"].values
        for i in range(len(group)):
            # Check if any future TARGET=1 within 12 months
            horizon = dates[i] + np.timedelta64(365, "D")
            if (targets[(dates > dates[i]) & (dates <= horizon)] == 1).any():
                df.loc[group.index[i], "TARGET_12M"] = 1

    return df


merged_data = add_TARGET_12M(merged_data)

# %%
# Function - example 2 (optional input parameters)
merged_data["YEAR"] = merged_data["REFERENCE_DATE"].dt.year

def dr_calculation(data, category_column, default_column = "TARGET", target_column = "TARGET_12M", date_column="REFERENCE_DATE", reference_month=12):
    """
    Calculates the default rate by a specified categorical column.

    Args:
        data (pd.Dataframe): Input dataframe containing at least the TARGET column,
                             the category column and the client ID column.
        category_column (str): The name of the categorical column to calculate the DR by (e.g. "AREA", "EDUCATION").
        id_column (str, optional): The name of the client ID column. Defaults to "ID_CLIENT".
        default_column (str, optional): The name of the column indicating whether client is in default. Defaults to "TARGET".
        target_column (str, optional): The name of the column indicating whether client defaulted next 12 months. Defaults to "TARGET_12M".
        date_column (str, optional): The name of the column for reference date. Defaults to "REFERENCE_DATE".
        reference_month (int, optional): Integer representing month for which the default rate by category is calculated. Defaults to "12".

    Returns:
        pd.series: Default rate by category for corresponding month, expressed as percentages.
    """
    reference_data = data[
    (data[date_column].dt.month == reference_month) & (data[default_column] == 0)
    ]

    DR_by_category = reference_data.groupby(category_column)[target_column].mean() * 100

    return DR_by_category


dr_by_year = dr_calculation(merged_data, "YEAR")
dr_by_area = dr_calculation(merged_data, "AREA")
print(dr_by_year, dr_by_area)  

# %%
# Function - example 3 (optional input parameters)
def dr_summary_table(data, category_column, default_column = "TARGET", target_column = "TARGET_12M", date_column="REFERENCE_DATE", reference_month=12):
    """
    Generates a summary table with default rate, number of defaults and number of observations
    grouped by a specified categorical column.

    Args:
        data (pd.DataFrame): Input dataframe containing at least the TARGET column,
                             the category column and the client ID column.
        category_column (str): The name of the categorical column to calculate the DR, the number of defaults
                               and the number of observations by (e.g. "AREA", "EDUCATION")
        id_column (str, optional): The name of the client ID column. Defaults to "ID_CLIENT".
        default_column (str, optional): The name of the column indicating whether client is in default. Defaults to "TARGET".
        target_column (str, optional): The name of the column indicating whether client defaulted next 12 months. Defaults to "TARGET_12M".
        date_column (str, optional): The name of the column for reference date. Defaults to "REFERENCE_DATE".
        reference_month (int, optional): Integer representing month for which the default rate by category is calculated. Defaults to "12".


    Returns:
        pd.DataFrame: A dataframe indexed by category_column with the following columns:
            - "DR": Default rate as a percentage (float)
            - "ndefs": Number of defaults (int)
            - "nobs": Total number of clients/observations (int)
    """
    reference_data = data[
    (data[date_column].dt.month == reference_month) & (data[default_column] == 0)
    ]

    stats_by_category = reference_data.groupby(category_column)[target_column].agg(
        DR="mean", ndefs="sum", nobs="count"
    )

    stats_by_category["DR"] = stats_by_category["DR"] * 100

    return stats_by_category


dr_table_year = dr_summary_table(merged_data, "YEAR")
dr_table_area = dr_summary_table(merged_data, "AREA")
print(dr_table_year, dr_table_area) 

# %% [markdown]
# ### Back to aggregated variables

# Firstly, remove already calculated DATE_DIFF, DUMMY AVG and trends variables
merged_data.drop(
    columns=[
        "DATE_DIFF",
        "DUMMY",
        "UNEMPLOYMENT_3M_AVG",
        "UNEMPLOYMENT_6M_AVG",
        "UNEMPLOYMENT_12M_AVG",
        "UNEMPLOYMENT_3M_TREND",
        "UNEMPLOYMENT_6M_TREND",
        "UNEMPLOYMENT_12M_TREND",
        "INFLATION_3M_AVG",
        "INFLATION_6M_AVG",
        "INFLATION_12M_AVG",
        "INFLATION_3M_TREND",
        "INFLATION_6M_TREND",
        "INFLATION_12M_TREND",
    ],
    inplace=True,
)
# %% [markdown]

# Assuming "REFERENCE_DATE" column is of datetime type, if not, convert it to datetime
merged_data["REFERENCE_DATE"] = pd.to_datetime(merged_data["REFERENCE_DATE"])

# Sort the DataFrame by "ID_CLIENT" and "REFERENCE_DATE" columns (PK)
merged_data = merged_data.sort_values(by=["ID_CLIENT", "REFERENCE_DATE"])

# Calculate the difference in days between consecutive dates
merged_data["DATE_DIFF"] = (
    merged_data.groupby("ID_CLIENT")["REFERENCE_DATE"].diff().dt.days.fillna(0)
)

# Assign a number to each continuous date series within "ID_CLIENT"
merged_data["DUMMY"] = (merged_data["DATE_DIFF"] > 31).cumsum()
merged_data = merged_data.sort_values(by=["ID_CLIENT", "DUMMY", "REFERENCE_DATE"])

# List of variables you want to process
var_list = [
    "MACRO_UNEMPLOYMENT_IDX",
    "MACRO_INFLATION_IDX",
]

# %%
# List of months and window sizes
months_list = [3, 6, 12]
window_list = [3, 6, 12]


# %%
def calculate_percentage_change(df, column, months_ago):
    """
    Calculates the percentage change of a specified column compared to its value
    a given number of months ago, grouped by client and the dummy variable.

    Args:
        df (pd.DataFrame): Input dataframe containing the specified column and grouping columns "ID_CLIENT" and "DUMMY".
        column (str): The column name for which to calculate percentage change.
        months_ago (int): Number of months to look back for the comparison.

    Returns:
         pd.Series: Percentage change values for each row. Returns NaN where division by zero occurs
                    or data is missing.
    """
    shifted_column = df.groupby(["ID_CLIENT", "DUMMY"])[column].shift(
        periods=months_ago
    )

    # Use try-except block to catch ZeroDivisionError
    try:
        result = ((df[column] / shifted_column) - 1) * 100
    except ZeroDivisionError:
        result = np.nan

    return result


def create_variable_changes(df, var_name, months_list):
    """
    Creates new columns in the dataframe representing percentage changes of a variable
    over multiple lookback periods (months).

    Args:
        df (pd.DataFrame): Input dataframe containing the variable and grouping columns used in function calculate_percentage_change.
        var_name (str): Name of the variable/column for which to calculate percentage changes.
        months_list (list of int): List of month offsets for which to calculate percentage changes.

    Returns:
        pd.DataFrame: A copy of input DataFrame with new columns added for each element of months_ago, containing the percentage change.
    """
    for months_ago in months_list:
        column_name = f"{var_name}_{months_ago}M_change"
        df[column_name] = calculate_percentage_change(df, var_name, months_ago)

    return df


def create_rolling_averages_and_sums(df, var_name, window_list):
    """
    Creates a new columns in the dataframe representing rolling averages and rolling sums
    for a specified variable over specified window sizes, grouped by client and the dummy variable.

    Args:
        df (pd.DataFrame): Input dataframe containing the specified variable and grouping columns "ID_CLIENT" and "DUMMY".
        var_name (str): Name of the variable to compute rolling averages and sums on.
        window_list (list of int): List of window sizes (in periods) over which to compute rolling metrics.

    Returns:
        pd.DataFrame: A copy of input DataFrame with new columns added for each element of window_list, containing the rolling averages and sums.

    Note:
        - The rolling calculations use a minimum number of periods equal to half the window size.
    """
    for window_size in window_list:
        avg_column_name = f"{var_name}_{window_size}_avg"
        sum_column_name = f"{var_name}_{window_size}_sum"
        df[avg_column_name] = (
            df.groupby(["ID_CLIENT", "DUMMY"])[var_name]
            .rolling(window=window_size, min_periods=window_size // 2)
            .mean()
            .reset_index(level=[0, 1], drop=True)
        )
        df[sum_column_name] = (
            df.groupby(["ID_CLIENT", "DUMMY"])[var_name]
            .rolling(window=window_size, min_periods=window_size // 2)
            .sum()
            .reset_index(level=[0, 1], drop=True)
        )

    return df


# %%
# Call the functions

for var_name in var_list:
    merged_data = create_variable_changes(merged_data, var_name, months_list)

# %%
for var_name in var_list:
    merged_data = create_rolling_averages_and_sums(merged_data, var_name, window_list)


# %%
def create_trend_variables(df, var_name_list):
    """
    Creates trend ratio features for a list of variables based on their rolling averages.

    Args:
        df (pd.DataFrame): DataFrame containing rolling average columns for each variable.
        var_name_list (list of str): List of base variable names to compute trend features for.

    Returns:
        pd.DataFrame: The input DataFrame with three new trend ratio columns per variable.
    """
    for var_name in var_name_list:
        df[f"{var_name}_Trend_3_6"] = np.divide(
            df[f"{var_name}_3_avg"],
            df[f"{var_name}_6_avg"],
            out=np.zeros_like(df[f"{var_name}_3_avg"]),
            where=df[f"{var_name}_6_avg"] != 0,
        )
        df[f"{var_name}_Trend_3_12"] = np.divide(
            df[f"{var_name}_3_avg"],
            df[f"{var_name}_12_avg"],
            out=np.zeros_like(df[f"{var_name}_3_avg"]),
            where=df[f"{var_name}_12_avg"] != 0,
        )
        df[f"{var_name}_Trend_6_12"] = np.divide(
            df[f"{var_name}_6_avg"],
            df[f"{var_name}_12_avg"],
            out=np.zeros_like(df[f"{var_name}_6_avg"]),
            where=df[f"{var_name}_12_avg"] != 0,
        )

    return df


# %%
# Create trend variables
merged_data = create_trend_variables(merged_data, var_list)

# Resetting index after sorting
merged_data = merged_data.reset_index(drop=True)

# %%
# Remove DPD_bin
merged_data.drop(columns=["DPD_bin"], inplace=True)

# %% [markdown]
# ### Replacement of NaNs

# Keep variables INCOME_MONTHLY_NET and INCOME2 with NaN also
merged_data["INCOME_WNAN"] = merged_data["INCOME_MONTHLY_NET"]
merged_data["INCOME2_WNAN"] = merged_data["INCOME2"]

# %%
# List of columns to exclude from replacement
columns_to_exclude = [
    "REFERENCE_DATE",
    "ID_CLIENT",
    "PRODUCT_TYPE",
    "ORIGINATION_DATE",
    "MONTHS_ON_BOOK",
    "TERM_MONTHS",
    "ID_LOAN",
    "TARGET",
    "TARGET_12M",
    "INCOME_WNAN",
    "INCOME2_WNAN"
]

cat_cols = merged_data.select_dtypes(include=["object", "category"]).columns

num_cols = merged_data.select_dtypes(
    include=["int64", "float64", "int32", "float32"]
).columns

# Create the list of flag columns to replace NaN values with 2 (category for NaN)
flag_cols_to_replace = [
    "FLAG_OWN_CAR",
    "HAS_MORTGAGE",
    "CURED_FLAG",
    "FOREIGN_ACCOUNT",
    "PENSION_FUNDS",
    "SALARY_ACCOUNT",
    "SAVING_ACCOUNT",
]

# Create the list of categorical columns to replace NaN values with 123456789
cat_cols_to_replace = [col for col in cat_cols if col not in columns_to_exclude]

# Create the list of numerical columns to replace NaN values with median
num_cols_to_replace = [
    col
    for col in num_cols
    if col not in columns_to_exclude and col not in flag_cols_to_replace
]

# Replace NaN values with 2 for specified columns
merged_data[flag_cols_to_replace] = merged_data[flag_cols_to_replace].fillna(2)

# Replace NaN values with 123456789 for specified columns
merged_data[cat_cols_to_replace] = merged_data[cat_cols_to_replace].fillna("123456789")

# Replace NaN values with median for specified columns
for col in num_cols_to_replace:
    median_value = merged_data[col].median()
    merged_data[col] = merged_data[col].fillna(median_value)

# %% [markdown]
# ### Data export to Excel
# %%
# Column arrangement
merged_data = merged_data[
    [
        col
        for col in merged_data.columns
        if col not in ["TARGET", "TARGET_12M", "ID_LOAN"]
    ]
    + ["TARGET", "TARGET_12M", "ID_LOAN"]
]
merged_data.head()

# %% [markdown]
# ### Month selection for final sample
# %%
# Default rate by months
merged_data["Month"] = merged_data["REFERENCE_DATE"].dt.month

# Exclude clients that are already in default
filtered = merged_data[merged_data["TARGET"] == 0].copy()

pivot_dr_month = filtered.pivot_table(
    values="TARGET_12M", index="Month", aggfunc="mean"
)

# Multiply the entire pivot table by 100
pivot_dr_month = pivot_dr_month * 100

print(pivot_dr_month)

# %%
# Choose final month
data_out = merged_data[(merged_data["Month"] == 6) & (merged_data["YEAR"] < 2024)]
data_out.head()

# %%
# Drop clients that are already in default
data_out = data_out[data_out["TARGET"] == 0].copy()

# %%
# Remove Month
data_out.drop(columns=["Month"], inplace=True)

# %% [markdown]
# ### Train Test split (80/20)
train_data, test_data = train_test_split(
    data_out, test_size=0.2, random_state=42, shuffle=True, stratify=data_out["TARGET_12M"]
)

# Add new variable to the original dataset
train_indices = train_data.index
test_indices = test_data.index

data_out["DATASET"] = "UNASSIGNED"
data_out.loc[train_indices, "DATASET"] = "TRAIN"
data_out.loc[test_indices, "DATASET"] = "TEST"

# %%
# Export data to excel
file_out_data = output_path + "/Final_sample.xlsx"
file_train_data = output_path + "/Train_sample.xlsx"
file_test_sample = output_path + "/Test_sample.xlsx"
data_out.to_excel(file_out_data)
train_data.to_excel(file_train_data)
test_data.to_excel(file_test_sample)

# %%
