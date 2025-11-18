# %%
import pandas as pd
import numpy as np
from optbinning import OptimalBinning
from pathlib import Path
import warnings
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import input_day1, output_day2_morning, output_day1, input_day2_morning
warnings.filterwarnings("ignore", category=FutureWarning, module="sklearn")
warnings.filterwarnings("ignore", message="DataFrameGroupBy.apply operated on the grouping columns")

# %% LOAD DATA INPUT DATAFRAME AND PREDICTOR INFO
input_sample = pd.read_excel(f"{output_day1}Train_sample.xlsx")


# %%
TARGET = "TARGET_12M"
predictor = "AGE"
breaks = [25, 40, 50]

# %% OPTB IS A CLASS, NOT A FUNCTION, FIRST INSTANTIATE
optb = OptimalBinning(
    name=predictor, dtype="numerical", solver="cp", user_splits=breaks
)

# %%
optb.fit(input_sample[predictor], input_sample[TARGET])

# %% A FRIENDLY SUMMARY CAN BE FOUND IN THE BINNING TABLE - MUST BE FIRST BUILT
binning_table = optb.binning_table
binning_table.build()

# %% DETAILED STAISTICS OF PERFORMANCE
binning_table.analysis()

# %%
print("OPTBINNING breaks done!")

# %%
