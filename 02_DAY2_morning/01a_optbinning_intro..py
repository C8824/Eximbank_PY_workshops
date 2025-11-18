
# %%
from pathlib import Path
import pandas as pd
from optbinning import OptimalBinning
import warnings
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import output_day1
warnings.filterwarnings("ignore", category=FutureWarning, module="sklearn")
warnings.filterwarnings("ignore", message="DataFrameGroupBy.apply operated on the grouping columns")

""" INTRODUCTION TO THE OPTBINNING PACKAGE"""

""" https://gnpalencia.org/optbinning/ """

# %% LOAD DATA INPUT DATAFRAME AND PREDICTOR INFO
input_sample = pd.read_excel(f"{output_day1}Train_sample.xlsx")

# %% SET TARGET COLUMN AND ANALYZE ONE PREDICTOR FOR NOW
TARGET = "TARGET_12M"
predictor = "YEARS_AT_EMPLOYER"
# %% OPTB IS A CLASS, NOT A FUNCTION, FIRST INSTANTIATE
optb = OptimalBinning(name=predictor, dtype="numerical", solver="cp")

# %% THEN FIT AS NEEDED AND INSPECT THE RESULTS
optb.fit(input_sample[predictor], input_sample[TARGET])

# %% A FRIENDLY SUMMARY CAN BE FOUND IN THE BINNING TABLE - MUST BE FIRST BUILT
binning_table = optb.binning_table
binning_table.build()

# %% DETAILED STAISTICS OF PERFORMANCE
binning_table.analysis()

# %% WE CAN INSPECT THE DEFAULT RATES WITHIN INDIVIDUAL BINS
binning_table.plot(metric="event_rate")

# %% AS WELL AS THE WEIGHT OF EVIDENCE METRICS
binning_table.plot(metric="woe")


# %% ONCE THE BINNING OBJECT IS FITTED, WE CAN USE TRANSFORM TO GET WOE-TRANSFORMED PREDICTOR
input_sample[f"{predictor}_woe"] = optb.transform(input_sample[predictor], metric="woe")
input_sample[
    ["REFERENCE_DATE", "ID_CLIENT", "TARGET_12M", predictor, f"{predictor}_woe"]
]

# %%
print("OPTBINNING intro done!")

# %%
