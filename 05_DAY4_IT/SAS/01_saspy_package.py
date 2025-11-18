# %% TERMINAL CONNECTION - Cant be run in the interactive window

# # The block below is how you do the initial PKCE login ONCE in a real terminal.
# # It prints the Viya auth URL that is clickable. Next, you paste back the ?code=..., and after connecting
# # you can inspect tokens (_token and _refresh) to create the reuse config -> file 00_sascfg_personal

# py -3

# import logging, sys, saspy, json
# from pprint import pprint

# logging.basicConfig(level=logging.DEBUG, handlers=[logging.StreamHandler(sys.stdout)], force=True)

# sas = saspy.SASsession(
#     cfgfile=r'C:\Users\VZ336CU\OneDrive - EY\Documents\Eximbank RO\Eximbank_PY_training\05_DAY4_IT\SAS\00_sascfg_personal.py',
#     cfgname='ViyaHTTP',
# )

# # Peek inside config to copy _token (access) and _refresh (refresh) for reuse.-

# pprint(vars(sas._io.sascfg))

# %% Import packages and initiate SAS session
import saspy                      # SASPy: Python <-> SAS Viya bridge
from IPython.display import HTML  # To render SAS HTML results nicely in VS Code/Jupyter

# Start a SAS session using your REUSE config (tokens already in the cfg file).
# This works fine in the Interactive Window—no PKCE prompt.

sas = saspy.SASsession(
    cfgfile=r'C:\Users\VZ336CU\OneDrive - EY\Documents\Eximbank RO\Eximbank_PY_training\05_DAY4_IT\SAS\00_sascfg_personal.py',
    cfgname='ViyaHTTPReuse'
)

# %% Get libraries and tables quickly
# Use DICTIONARY.TABLES (metadata) to list tables fast without heavy procedures.
code = """
proc sql;
  create table work.dslist_fast as
  select libname, memname, nobs, memtype
  from dictionary.tables
  order by libname, memname;
quit;
"""
sas.submit(code) # run the SQL in SAS; results land in WORK.DSLIST_FAST (server side)

# Pull it into pandas
df_list = sas.sasdata2dataframe(table='dslist_fast', libref='work')

# Normalize columns for easier filtering
df_list.columns = [c.lower() for c in df_list.columns]

# Preview some results
print(df_list.head(20))

print(df_list['libname'].unique())

# %% Show tables in library sashelp - ugly printing
sas.datasets(libref='sashelp')

# %% PROC MEANS
# Submit native SAS code from Python; capture the listing (HTML) and render it.
res = sas.submit("""
proc means data=sashelp.cars;
    class type;
    var horsepower weight;
run;
""")
HTML(res['LST'])

# %% SIMPLE REGRESSION
# Another SAS example: linear regression with PROC REG.
res = sas.submit("""
proc reg data=sashelp.class;
    model weight = height;
run;
quit;
""")
HTML(res['LST'])

# %% Get a SAS dataset into pandas
# Server-side SAS dataset -> client-side pandas DataFrame (for Python analysis).
df = sas.sasdata2dataframe(table='class', libref='sashelp')
df.head()

# %% Send a pandas DataFrame back into SAS
# pandas -> SAS dataset (WORK is session-local, temporary on the server).
sas.df2sd(df, table='class_copy', libref='work')
# Run a SAS procedure on the new WORK dataset to prove the round-trip.
sas.submit("proc means data=work.class_copy; run;")

# %% Work with SAS dataset as pandas
# Another example: pull a bigger SASHELP table into pandas and analyze/plot in Python.
df = sas.sasdata2dataframe(table='cars', libref='sashelp')
# Pandas groupby/agg + plot (matplotlib): average horsepower per car type.
df.groupby('Type')['Horsepower'].mean().plot(kind='bar', title='Avg HP by Car Type')

# %%
