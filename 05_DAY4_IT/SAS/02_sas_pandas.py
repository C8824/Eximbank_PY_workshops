
# %%
import sys
from pathlib import Path
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from config import input_day4

# %% Load local file and print basic info
sas_df = pd.read_sas(input_day4 + 'eventrepository.sas7bdat', format="sas7bdat", encoding="utf-8")

print(f"rows={sas_df.shape[0]:,}  cols={sas_df.shape[1]}")
print(sas_df.head())
print("\nDtypes:\n", sas_df.dtypes)

# %% Work with file as pandas dataframe
sas_df['_VALUE_'].mean()

# %% Work with file as pandas dataframe
by_year = (
    sas_df.assign(year=sas_df["_STARTDATE_"].dt.year)
      .groupby("year")
      .size()
      .reset_index(name="n_rows")
      .sort_values("year")
)
by_year

# %%
