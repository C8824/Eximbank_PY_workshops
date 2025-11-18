
# %% IMPORT PACKAGES & FUNCTIONS
import pandas as pd
import numpy as np
from pathlib import Path
import os
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import output_day3, input_day3
from functions import (
    save_output,
    create_binning_folder,
    pairwise_correlation_runner,
)
# %% SET WORKING DIRECTORY
output_path = output_day3
output_folder = "Output_Data/03_multivariate_analysis"
output_table_name = "df_train"
# Check if the output directory exists, if not create it
if not os.path.exists(output_day3):
    os.makedirs(output_day3)
# %% LOAD DATA WITH PREDICTOR INFO
pred_info = pd.read_pickle(
    f"{input_day3}/master_var_treat_univ.pkl"
)
input_sample = pd.read_pickle(
    f"{input_day3}/df_train_var_treat_univ.pkl"
)
# create binning folder
create_binning_folder(output_folder)
# %% PAIRWISE CORRELATION
# define variables
variables = [
    key
    for key in input_sample.columns
    if key.endswith("_woe") and key not in ["TARGET_12M", "REFERENCE_DATE", "ID_CLIENT"]
]
# calculate correlation for defined variables
corr_long = pairwise_correlation_runner(
    input_sample=input_sample,
    variables=variables,
    corr_method="spearman",
    output_folder=output_folder,
    master_table=pred_info,
)
# %% REMOVE HIGHLY CORRELATED VARIABLES
corr_long = corr_long.loc[(corr_long["CORR_ABS"] > 0.7) & (corr_long["CORR_ABS"] <= 1)]
var_to_exclude = []
var_visited = []
for i in range(len(corr_long) - 1):
    if corr_long["Code_X"][i] in var_visited or corr_long["Code_Y"][i] in var_visited:
        continue
    else:
        if (
            pred_info[pred_info["Code_BN"] == corr_long["Code_X"][i]]["SD"].to_numpy()[
                0
            ]
            < pred_info[pred_info["Code_BN"] == corr_long["Code_Y"][i]][
                "SD"
            ].to_numpy()[0]
        ):
            var_to_exclude.append(corr_long["Code_X"][i])
            var_visited.append(corr_long["Code_X"][i])
        else:
            var_to_exclude.append(corr_long["Code_Y"][i])
            var_visited.append(corr_long["Code_Y"][i])
input_sample.drop(var_to_exclude, axis=1, inplace=True)
# %% RERUN CORRELATION AFTER EXCLUSIONS
corr_excl = pairwise_correlation_runner(
    input_sample=input_sample,
    variables=[v for v in variables if v not in var_to_exclude],
    corr_method="spearman",
    output_folder=output_folder,
    master_table=pred_info,
)
pred_info["Excl_performed_in_mltv_corr>0.7_sd"] = np.where(
    pred_info["Code_BN"].isin(var_to_exclude), 1, 0
)
# %% FINAL RESULTS
# save updated sample
save_output(
    df=input_sample,
    output_type="PKL",
    output_name=f"{output_table_name}_mltv",
    output_folder=output_folder,
)
# save update master
save_output(
    df=pred_info,
    output_type="PKL",
    output_name="master_mltv",
    output_folder=output_folder,
)
# %%
