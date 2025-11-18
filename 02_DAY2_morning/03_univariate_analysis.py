# %%
import numpy as np
import pandas as pd
from functions import create_binning_folder, save_output, test_somers_d
from pathlib import Path
import warnings
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import input_day1, output_day2_morning, output_day1, input_day2_morning
warnings.filterwarnings("ignore", category=FutureWarning, module="sklearn")
warnings.filterwarnings("ignore", message="DataFrameGroupBy.apply operated on the grouping columns")


# %% LOAD DATA WITH PREDICTOR INFO
input_sample = pd.read_pickle(
     f"{output_day2_morning}/01_univariate/binning_assessment/df_train_post_binning.pkl"
)

pred_info = pd.read_pickle(
    f"{output_day2_morning}/01_univariate/binning_assessment/pred_info_post_binning.pkl"
)

# %% INITIATE AND CREATE OUTPUT FOLDER
output_folder_res = "Output_Data/02_performance"
output_folder_data = "Output_Data/02_performance"
output_table_name = "df_train"

create_binning_folder(output_folder_res)

# %% GET VARIABLES THAT HAVE WOE APPENDED IN THE INPUT SAMPLE FROM PREVIOUS STEP
variables = [
    key
    for key in input_sample.columns
    if key.endswith("_woe") and key not in ["TARGET_12M", "REFERENCE_DATE", "ID_CLIENT"]
]

"""INITIALIZING OVERVIEW OF RESULTS DATAFRAME AND ASSIGNING TARGET VARIABLE"""
sd_overview = pd.DataFrame(columns=["Code", "SD"])
target_col = "TARGET_12M"

# %% COMPUTE SOMERS'D FOR EVERY WOE COLUMN AND CREATE A DATAFRAME WITH OVERVIEW OF THE RESULT
# loop over variables
for i in variables:
    # calculate Somer's D
    sd = test_somers_d(input_sample=input_sample, x_column=target_col, y_column=i).loc[
        0, "SD"
    ]
    # extract result
    sd_overview = pd.concat(
        [sd_overview, pd.DataFrame([{"Code": i, "SD": sd}])],
        ignore_index=True,
    )


# %% CONVERT 'CODE' TO BE INDEX
sd_overview = sd_overview.set_index("Code")
"""ADD INFO FROM SOMERS D TO MASTER"""

# add information about Somers' D to master
pred_info = pred_info.merge(
    sd_overview, how="left", left_on="Code_BN", right_index=True
)

"""EXCLUSION CONDITION FROM CONFIG"""
exclusion_condition = f"SD.abs() < 0.1"


"""PERFORM EXCLUSION OF THOSE VARIABLES THAT MEET THE EXCLUSION CONDITION"""
index_loc = pred_info.query(exclusion_condition).index
pred_info["Excl_performed_in_univ_SD<0.1"] = np.where(
    pred_info.index.isin(index_loc), 1, 0
)
var_to_exclude = pred_info.loc[pred_info["Excl_performed_in_univ_SD<0.1"] == 1, "Code"]

# select only variables from var_to_exclude that are in the sample
var_to_exclude = [
    key
    for key in var_to_exclude
    if key in input_sample.columns
    and key not in ["TARGET_12M", "REFERENCE_DATE", "ID_CLIENT"]
]

# exclude variables from sample
input_sample.drop(var_to_exclude, axis=1, inplace=True)

"""SAVING THE OUTPUTS"""
# save updated sample
save_output(
    df=input_sample,
    output_type="PKL",
    output_name=f"{output_table_name}_var_treat_univ",
    output_folder=output_folder_data,
)

# save update master
save_output(
    df=pred_info,
    output_type="PKL",
    output_name="master_var_treat_univ",
    output_folder=output_folder_data,
)

# performance result
save_output(
    df=sd_overview,
    output_type="XLSX",
    output_name="performance_overview",
    output_folder=output_folder_res,
)

# %%
print("Univariate analysis done!")

# %%
