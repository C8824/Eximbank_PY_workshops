# %% IMPORT PACKAGES & FUNCTIONS
import pickle
import numpy as np
import pandas as pd
import statsmodels.api as sm
from pathlib import Path
import sys
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import StratifiedKFold
from mlxtend.feature_selection import SequentialFeatureSelector as SFS
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import input_day3
from functions import create_folder, backward_elimination_pvalue, stepwise_selection
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegressionCV

# %% SET WORKING DIRECTORY
create_folder(folder_path="Output_Data/04_model_estimation")

# %% "LOAD PREDICTOR INFO AND INPUT DATASET ALONG WITH BINNING RESULT
pred_info = pd.read_pickle("Output_Data/03_multivariate_analysis" + "/master_mltv.pkl")
input_sample = pd.read_pickle(
    "Output_Data/03_multivariate_analysis" + "/df_train_mltv.pkl"
)
bin_res = pd.read_pickle(input_day3 + "/binning_object.pkl")
# %% DATA PREPARATION
# extract the binning information from binning pickle to df
binning_result = pd.DataFrame()
for key in bin_res:
    bin_res[key]["Overview"]["Code"] = key
    binning_result = pd.concat([binning_result, bin_res[key]["Overview"]], axis=0)
# extract vars with woe
variables = [
    key
    for key in input_sample.columns
    if key.endswith("_woe") and key not in ["TARGET_12M", "REFERENCE_DATE", "ID_CLIENT"]
]
# define 'expert' shortlist
variables_expert = [
    "MONTHS_ON_BOOK_woe",
    "TERM_MONTHS_woe",
    "AGE_woe",
    "YEARS_AT_EMPLOYER_woe",
]
# construct predictor matrix and target column
y = input_sample["TARGET_12M"]
x = input_sample[variables_expert]
# %% PERFORM LOGISTIC REGRESSION ON X AND Y AND SAVE THE OUTPUT
# %% STATSMODELS - THE "R-STYLE" PACKAGE
# https://www.statsmodels.org/stable/index.html
# add intercept to predictor matrix
x = sm.add_constant(x).rename(columns={"const": "intercept"})
# logistic regression
logit_mod = sm.Logit(endog=y, exog=x)
estimated_model = logit_mod.fit(disp=0)
# parameters for logistic regression
# estimated_model = logit_mod.fit(
#     maxiter=1000,method='bfgs', disp=0
# )
estimated_model.summary()
# predictions
preds = pd.DataFrame({"prediction": estimated_model.predict(sm.add_constant(x))})
# p-values
p_values = pd.DataFrame(
    {
        "variable": estimated_model.pvalues.index,
        "p_value": estimated_model.pvalues.values,
    }
)
# coefficients
params_eval = pd.DataFrame(
    {
        "variable": estimated_model.params.index,
        "coef": estimated_model.params.values,
        "std_error": estimated_model.bse.values,
    }
)
# save the estimated model as pkl
with open("Output_Data/04_model_estimation/estimated_model_expert.pkl", "wb") as file:
    pickle.dump(estimated_model, file)
# %% SKLEARN - not widely used, no nice output + standard errors
# https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html
# perform logistic regression on x and y and inspect coefficients
clf = LogisticRegression().fit(input_sample[variables], input_sample["TARGET_12M"])
preds_clf = clf.predict_proba(input_sample[variables])

# intercept
print(f"Intercept: {clf.intercept_[0]:.4f}\n")

# pair feature names with coefficients
coef_table = pd.DataFrame({"Variable": variables, "Coefficient": clf.coef_[0]})

print(coef_table.to_string(index=False))

# save the estimated model as pkl
with open("Output_Data/04_model_estimation/estimated_model_M001.pkl", "wb") as file:
    pickle.dump(estimated_model, file)
print("Model estimation done!")
# %% STEPWISE SELECTION
# define variable for stepwise selection
candidate_vars = [
    "TERM_MONTHS_woe",
    "AGE_woe",
    "CNT_CHILDREN_woe",
    "YEARS_AT_EMPLOYER_woe",
    # 'INCOME2_woe',
    "MARITAL_STATUS_woe",
    "YEARS_AT_ADDRESS_woe",
    "EMPLOYMENT_STATUS_woe",
    "SALARY_ACCOUNT_woe",
    "SAVING_ACCOUNT_woe",
]
# execute stepwise selection
estimated_model = stepwise_selection(
    data=input_sample,
    response="TARGET_12M",
    candidate_vars=candidate_vars,
    # candidate_vars = variables,
    max_vars=4,  # limit
    verbose=True,
)
# final model sumamry
estimated_model.summary()

# %% "AFTER STEPWISE" selection
# Variables from model after using stepwise method
selected_variables = [v for v in estimated_model.params.index if v != "intercept"]
back_model = backward_elimination_pvalue(
    data=input_sample,
    response="TARGET_12M",
    initial_vars=selected_variables,
    alpha=0.05,
    verbose=True,
)
back_model.summary()
# %%
with open("Output_Data/04_model_estimation/estimated_model_M001.pkl", "wb") as file:
    pickle.dump(back_model, file)

# %% MLXTEND 
# expects: input_sample DataFrame already in memory
# target column: "TARGET_12M"
# candidate predictors: *_woe (adjust if needed)
target_col = "TARGET_12M"
candidate_vars = [
    c
    for c in input_sample.columns
    if c.endswith("_woe") and c not in [target_col, "REFERENCE_DATE", "ID_CLIENT"]
]
X = input_sample[candidate_vars].copy()
y = input_sample[target_col].astype(int).copy()
# base estimator = logistic regression
logit = LogisticRegression(penalty="l2", solver="liblinear", max_iter=1000)
# define the sequential selector
sfs = SFS(
    estimator=logit,
    k_features=(1,4),  # search best subset size 
    forward=True,  # True = forward, False = backward
    floating=False,  # True = stepwise (floating)
    scoring="roc_auc",
    cv=StratifiedKFold(n_splits=5),
    n_jobs=-1,
)
# fit
sfs = sfs.fit(X.values, y.values)
# selected feature indices and names
selected_idx = list(sfs.k_feature_idx_)
selected_names = [X.columns[i] for i in selected_idx]
print("Selected features:", selected_names)
print("Best CV ROC AUC:", sfs.k_score_)

# %% LASSO
# adjust a scale
scaler = StandardScaler()
scaler.fit(X)
X_scaled = scaler.transform(X)

# Logistic regression with L1 + CV (no Pipeline)
logit_l1_cv = LogisticRegressionCV(
    Cs=10,
    cv=5,
    penalty="l1",
    solver="liblinear",   # supports L1
    scoring="roc_auc",
    max_iter=1000,
    refit=True,
    n_jobs=-1
)

logit_l1_cv.fit(X_scaled, y)

#  Inspect selected features (non-zero coefs)

coefs = logit_l1_cv.coef_.ravel()
feature_names = X.columns

coef_table = pd.DataFrame({
    "feature": feature_names,
    "coef": coefs
})

selected = coef_table[coef_table["coef"] != 0].sort_values(
    "coef", key=np.abs, ascending=False
)

print("\nBest C chosen by CV:", logit_l1_cv.C_[0])
print("\nSelected features (L1 != 0):")
print(selected)
#%%