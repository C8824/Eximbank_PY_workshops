# %%
import numpy as np
import pandas as pd
from pathlib import Path
import warnings
warnings.filterwarnings("ignore", category=FutureWarning, module="sklearn")
warnings.filterwarnings("ignore", message="DataFrameGroupBy.apply operated on the grouping columns")
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import input_day1, output_day2_morning, output_day1, input_day2_morning
from functions import (
    binning_result_output_pd_xlsx,
    create_binning_folder,
    create_folder,
    estimate_binning_opt_binning,
    save_output,
)

# %% LOAD DATA INPUT DATAFRAME AND PREDICTOR INFO
input_sample = pd.read_excel(f"{output_day1}Train_sample.xlsx")
binning_folder = f"{output_day2_morning}/01_univariate/binning_assessment"
pred_info = pd.read_excel(f"{output_day2_morning}/Pred_info.xlsx")

# %% CHANGE CATEGORICALS TO NUMERICS

# IDENTIFY CATEGORICAL COLUMNS
non_numeric_cols = input_sample[pred_info["Code"]].select_dtypes(exclude=['number']).columns.tolist()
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

# %%
"""BINNING SETTINGS TO TRY OUT IN AUTO MODE"""
binning_settings_all = {
    "B1_auto": {"solver": "mip"},
    # "B1_auto_asc_desc": {
    #     config.bn_settings_mon_trend: config.bn_settings_mon_trend_auto_asc_desc
    # },
    "B1_auto_asc_desc_nb_7_005_040": {
        "solver": "mip",
        "monotonic_trend": "auto_asc_desc",
        "max_n_bins": 7,
        "max_bin_size": 0.40,
        "min_bin_size": 0.05,
    },
    # "B1_auto_asc_desc_nb_5_005_040": {
    #     config.bn_settings_mon_trend: config.bn_settings_mon_trend_auto_asc_desc,
    #     config.bn_settings_max_n_bins: 5,
    #     config.bn_settings_max_bin_size: 0.40,
    #     config.bn_settings_min_bin_size: 0.05,
    # },
    # "B1_auto_asc_desc_nb_7_003_040": {
    #     config.bn_settings_mon_trend: config.bn_settings_mon_trend_auto_asc_desc,
    #     config.bn_settings_max_n_bins: 7,
    #     config.bn_settings_max_bin_size: 0.40,
    #     config.bn_settings_min_bin_size: 0.03,
    # },
    # "B1_auto_asc_desc_nb_5_003_040": {
    #     config.bn_settings_mon_trend: config.bn_settings_mon_trend_auto_asc_desc,
    #     config.bn_settings_max_n_bins: 5,
    #     config.bn_settings_max_bin_size: 0.40,
    #     config.bn_settings_min_bin_size: 0.03,
    # },
    # "B1_auto_heur_nb_7_005_040": {
    #     config.bn_settings_mon_trend: config.bn_settings_mon_trend_auto_heuristic,
    #     config.bn_settings_max_n_bins: 7,
    #     config.bn_settings_max_bin_size: 0.40,
    #     config.bn_settings_min_bin_size: 0.05,
    # },
    # "B1_auto_heur_nb_5_005_040": {
    #     config.bn_settings_mon_trend: config.bn_settings_mon_trend_auto_heuristic,
    #     config.bn_settings_max_n_bins: 5,
    #     config.bn_settings_max_bin_size: 0.40,
    #     config.bn_settings_min_bin_size: 0.05,
    # },
    # "B1_auto_heur_nb_7_003_040": {
    #     config.bn_settings_mon_trend: config.bn_settings_mon_trend_auto_heuristic,
    #     config.bn_settings_max_n_bins: 7,
    #     config.bn_settings_max_bin_size: 0.40,
    #     config.bn_settings_min_bin_size: 0.03,
    # },
    # "B1_auto_heur_nb_5_003_040": {
    #     config.bn_settings_mon_trend: config.bn_settings_mon_trend_auto_heuristic,
    #     config.bn_settings_max_n_bins: 5,
    #     config.bn_settings_max_bin_size: 0.40,
    #     config.bn_settings_min_bin_size: 0.03,
    # },
}

"""EXTRACT PREDICTOR COLUMNS"""
predictors = pred_info["Code"].dropna().astype(str).tolist()

"""PERFORM AUTOMATIC BINNING FOR EVERY SETTING"""
for key in binning_settings_all:
    print(key)

    # Extract binning settings and create folder with results
    binning_settings = binning_settings_all[key]
    subfolder_name = key
    subfolder_overwrite = False
    binning_folder_key = binning_folder + "/" + subfolder_name

    # # create folder according to specification
    binning_folder_key = create_binning_folder(
        folder_path=binning_folder_key, overwrite=subfolder_overwrite
    )
    # create subfolder for binning plots
    create_folder(folder_path=f"{binning_folder_key}/Binning_plots")
    binning_method = "AUTO"

    """GET THE RESULTS"""
    df_train, bin_res, bin_obj = estimate_binning_opt_binning(
        input_sample, predictors, pred_info, binning_method, binning_settings
    )

    """CREATE FULLRESULT OVERVIEW"""

    def extract_from_res(x):
        var_info_pred = x["Variable information"]
        return {
            "Factor": var_info_pred.loc[
                var_info_pred["CATEGORY"] == "Factor", "VALUE"
            ].values[0],
            "SD": var_info_pred.loc[var_info_pred["CATEGORY"] == "SD", "VALUE"].values[
                0
            ],
            "MONOTONIC": var_info_pred.loc[
                var_info_pred["CATEGORY"] == "MONOTONIC", "VALUE"
            ].values[0],
        }

    res_ov = {key: extract_from_res(bin_res[key]) for key in bin_res}
    res_ov = pd.DataFrame(res_ov).T.reset_index()
    res_ov.insert(len(res_ov.columns), "SD_ABS", res_ov["SD"].abs())

    res_ov.sort_values(by=["SD_ABS"], ascending=False, inplace=True)

    """SAVE OUTPUTS"""
    save_output(
        df=bin_obj,
        output_type="PKL",
        output_name="binning_result_base",
        output_folder=binning_folder_key,
    )

    output_name = "binning"
    # create excel overview
    bin_final = {
        "Overview": res_ov,
        "Details": bin_res,
    }
    binning_result_output_pd_xlsx(
        results=bin_final, output_folder=binning_folder_key, output_name=output_name
    )

# %%
print("Automatic binning done!")

# %%
