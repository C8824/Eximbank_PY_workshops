# %%
import os
import sys
import shutil
from pathlib import Path
import pandas as pd
from optbinning import OptimalBinning
import numpy as np
from scipy.stats._stats import _kendall_dis
import matplotlib.pyplot as plt
import openpyxl
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.utils import get_column_letter
from openpyxl.styles import Alignment
from openpyxl import formatting, styles
from os import path
import ast
import pickle
import getpass
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import input_day1, output_day2_morning, output_day1, input_day2_morning

import statsmodels.api as sm
from sklearn.linear_model import LogisticRegression
from sklearn.feature_selection import RFE
from sklearn.feature_selection import RFECV
from sklearn.model_selection import train_test_split

# Check if the output directory exists, if not create it
if not os.path.exists(output_day2_morning):
    os.makedirs(output_day2_morning)



# %%
"""LOAD LONGLIST AND TRAIN DATASET INTO DATAFRAMES"""
longlist = pd.read_excel(f"{input_day1}Longlist.xlsx")
input_sample = pd.read_excel(f"{output_day1}Train_sample.xlsx")


# %%
"""INITIALIZING DATAFRAME WITH INFORMATION ABOUT PREDICTORS"""
pred_info = pd.DataFrame(columns=["Code", "Factor"])

# %%
for i in range(len(longlist)):
    # Extract factor and code
    factor = longlist["Factor"][i]
    code = longlist["Code"][i]

    # Each factor is a root of all possible variants in predictors, extract all of those possible variants from the code
    subname_arr = [x for x in input_sample.columns if code in x]
    delim = "_"

    for j in range(len(subname_arr)):
        # Split name of predictor on first occurence of delimiter to get the suffix
        split = [subname_arr[j].split(delim, 1)[0]] + [
            delim + e
            for e in subname_arr[j].split(delim, 1)[1:]
            if e not in subname_arr[j].split(delim, 1)[0]
        ]

        if len(split) == 1:
            split.append("")

        # Append the suffix to factor and create the array with predictor and its suffixed name
        factory = factor + "" + split[1]
        ara = [subname_arr[j], factory]

        if ara[0] in pred_info.values:
            continue
        else:
            # Append to the initialized predictor info DataFrame
            pred_info.loc[len(pred_info)] = ara
pred_info

# Save to excel
pred_info.to_excel(f"{output_day2_morning}Pred_info.xlsx")
# %%
