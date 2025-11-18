# %%
import ast
import numpy as np
import pandas as pd
from pathlib import Path
import warnings
from functions import (
    binning_result_output_pd_xlsx,
    create_binning_folder,
    create_folder,
    estimate_binning_opt_binning,
    save_output,
)
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import input_day1, output_day2_morning, output_day1, input_day2_morning
warnings.filterwarnings("ignore", category=FutureWarning, module="sklearn")
warnings.filterwarnings("ignore", message="DataFrameGroupBy.apply operated on the grouping columns")



# %% LOAD DATA INPUT DATAFRAME AND PREDICTOR INFO
input_sample = pd.read_excel(f"{output_day1}Train_sample.xlsx")
binning_folder = f"{output_day2_morning}01_univariate/binning_assessment"
pred_info = pd.read_excel(f"{output_day2_morning}/Pred_info.xlsx")

# %% LOAD DATA INPUT DATAFRAME AND PREDICTOR INFO
predictors_all = set(pred_info["Code"].dropna().astype(str).tolist())

# %% LOAD FILE WITH MANUALLY WRITTEN BREAKS
breaks_df = pd.read_excel(
    f"{input_day2_morning}/BINNING_MANUAL.xlsx",
    sheet_name="MANUAL",
)
breaks_df = breaks_df.loc[
    ~breaks_df["MANUAL_BREAKS"].isnull(), ["Code", "MANUAL_BREAKS"]
]
breaks_df["MANUAL_BREAKS"] = breaks_df["MANUAL_BREAKS"].apply(ast.literal_eval)
breaks_dict = breaks_df.set_index("Code").to_dict()["MANUAL_BREAKS"]

predictors = breaks_df["Code"]

# %%
# IDENTIFY CATEGORICAL COLUMNS
non_numeric_cols = input_sample[breaks_df["Code"]].select_dtypes(exclude=['number']).columns.tolist()
print(non_numeric_cols)

category_mappings = {
    col: dict(enumerate(input_sample[col].astype('category').cat.categories))
    for col in non_numeric_cols
}

input_sample[non_numeric_cols] = (
    input_sample[non_numeric_cols]
    .apply(lambda col: col.astype('category').cat.codes)
    .replace(-1, np.nan)
)


# %% CREATE SUBFOLDER
binning_folder_key = binning_folder + "/" + "B1_manual"
subfolder_overwrite = True

# create folder according to specification
binning_folder_key = create_binning_folder(
    folder_path=binning_folder_key, overwrite=subfolder_overwrite
)

binning_method = "MANUAL"

# %% GET THE RESULTS FOR EACH SET OF BREAKS
input_sample, bin_res, bin_obj = estimate_binning_opt_binning(
    input_sample,
    predictors,
    pred_info=pred_info,
    binning_method=binning_method,
    breaks_dict=breaks_dict,
)


# %% CREATE FULL RESULT OVERVIEW
def extract_from_res(x):
    var_info_pred = x["Variable information"]
    return {
        "Factor": var_info_pred.loc[
            var_info_pred["CATEGORY"] == "Factor", "VALUE"
        ].values[0],
        "SD": var_info_pred.loc[var_info_pred["CATEGORY"] == "SD", "VALUE"].values[0],
        "MONOTONIC": var_info_pred.loc[
            var_info_pred["CATEGORY"] == "MONOTONIC", "VALUE"
        ].values[0],
    }


res_ov = {key: extract_from_res(bin_res[key]) for key in bin_res}
res_ov = pd.DataFrame(res_ov).T.reset_index()
res_ov.insert(len(res_ov.columns), "SD_ABS", res_ov["SD"].abs())

res_ov.sort_values(by=["SD_ABS"], ascending=False, inplace=True)
save_output(
    df=bin_obj,
    output_type="PKL",
    output_name="binning_result_base",
    output_folder=binning_folder_key,
)

# %% CREATE ANOTHER BINNING TABLE - DF WITH OVERVIEW OF BINS
df_bin_ov = {key: bin_res[key]["Overview"] for key in bin_res}
df_bin_ov = (
    pd.concat(df_bin_ov)
    .reset_index(level=0, drop=False)
    .rename(columns={"level_0": "Code"})
    .reset_index()
)
df_bin_ov = df_bin_ov.loc[df_bin_ov["Bin"] != "", :]

output_name = "binning"
# create excel overview
bin_final = {"Overview": res_ov, "Details": bin_res}

"""SAVE OUTPUTS"""
save_output(
    df=bin_res,
    output_type="PKL",
    output_name="binning_object",
    output_folder=binning_folder,
)

binning_result_output_pd_xlsx(
    results=bin_final, output_folder=binning_folder_key, output_name=output_name
)

"""ADD TO PREDICTOR INFO TABLE A COLUMN WITH NAMES OF WOE COLUMNS"""
pred_info["Code_BN"] = np.where(
    pred_info["Code"].isin(bin_obj.keys()),
    pred_info["Code"] + "_woe",
    str(np.nan),
)


"""REMOVE UNBINNED PREDICTORS"""
predictors_to_remove = list(set(predictors_all) - set(predictors))
input_sample.drop(columns=predictors_to_remove, inplace=True)


"""SAVE THE REST OF OUTPUTS"""
output_table_name = "df_train"
output_folder_data = "Output_Data/01_univariate/binning_assessment"

# save updated sample
save_output(
    df=input_sample,
    output_type="PKL",
    output_name=f"{output_table_name}_post_binning",
    output_folder=output_folder_data
)

# save master_table
save_output(
    df=pred_info,
    output_type="PKL",
    output_name="pred_info_post_binning",
    output_folder=output_folder_data,
)

# %%
print("Manual binning done!")

# %%
