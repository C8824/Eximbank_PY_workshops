# %%
import pandas as pd
import numpy as np
from optbinning import OptimalBinning
from pathlib import Path
import warnings
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import output_day1
warnings.filterwarnings("ignore", category=FutureWarning, module="sklearn")
warnings.filterwarnings("ignore", message="DataFrameGroupBy.apply operated on the grouping columns")

# %% LOAD DATA INPUT DATAFRAME AND PREDICTOR INFO
input_sample = pd.read_excel(f"{output_day1}Train_sample.xlsx")

# %% SET TARGET COLUMN AND ANALYZE ONE PREDICTOR FOR NOW
TARGET = "TARGET_12M"
predictor = "EMPLOYMENT_SECTOR"

# %% OPTB IS A CLASS, NOT A FUNCTION, FIRST INSTANTIATE
# NOTE THE categorical dtype
optb = OptimalBinning(name=predictor, dtype="categorical", solver="cp")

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

# %% GET UNIQUE VALUES
print(input_sample[predictor].unique())


# %% LET'S SIMULATE HAVING SOME MISSINGS IN THE PREDICTOR
input_sample_miss = input_sample.copy(deep=True)
input_sample_miss[predictor] = np.where(
    input_sample_miss[predictor] == "Service", np.nan, input_sample_miss[predictor]
)

# %% WE CAN ALSO DEFINE SPECIAL BINS BASED ON SOME VALUES
special = ["Sales", "Skilled", "Other"]

optb_special = OptimalBinning(
    name=predictor, dtype="categorical", solver="cp", special_codes=special
)
optb_special.fit(
    input_sample_miss[predictor],
    input_sample_miss[TARGET],
)
binning_table_special = optb_special.binning_table
binning_table_special.build()

# %%
print("OPTBINNING categorical done!")

# %%
