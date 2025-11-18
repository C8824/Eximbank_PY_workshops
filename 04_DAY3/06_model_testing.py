# %% PACKAGES
import pandas as pd
import numpy as np
import pickle
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import  output_day3, input_day3
from functions import test_somers_d, save_output
from scipy.stats import binomtest  # exact binomial test
from matplotlib.ticker import PercentFormatter
from sklearn.utils import resample
import statsmodels.api as sm
import matplotlib.pyplot as plt

# %% DATA LOAD
model_number = "M001"  # name (number) of the model
with open("Output_Data/04_model_estimation/estimated_model_M001.pkl", "rb") as file:
    model = pickle.load(file)
pred_info = pd.read_excel(f"{input_day3}/Pred_info.xlsx")

train_sample = pd.read_pickle("Output_Data/03_multivariate_analysis" + "/df_train_mltv.pkl")
test_sample = pd.read_excel(f"{input_day3}Test_sample.xlsx")

bn = pd.read_pickle(f"{input_day3}/binning_object.pkl")
categorical_mapping = pd.read_pickle(f"{input_day3}/categorical_dictionary.pkl")
breaks_df = pd.read_excel(
    f"{input_day3}/BINNING_MANUAL.xlsx",
    sheet_name="MANUAL",
)
target_col = "TARGET_12M"

# %% EXTRACT PREDICTORS
# list of predictors
predictors = list(model.params.index)
predictors_no_woe = {p.removesuffix("_woe") for p in predictors}
# model coefficients
model_coefficients = model.params

# %% PREPARE TEST SET
# Replace categorical variables using the dictionary

non_numeric_cols = test_sample[breaks_df["Code"]].select_dtypes(exclude=['number']).columns.tolist()

# Adjust mapping
label_to_code = {col: {label: code for code, label in m.items()}
                 for col, m in categorical_mapping.items()}

for col in non_numeric_cols:
    mapping = label_to_code[col]  
    test_sample[col] = test_sample[col].map(mapping)

# %%
for pred in predictors_no_woe:              
    entry = bn.get(pred)
    if not (isinstance(entry, dict) and "Binning object" in entry):
        continue
    ob = entry["Binning object"]
    s = pd.to_numeric(test_sample[pred], errors="coerce")
    test_sample[pred + "_woe"] = ob.transform(
        s, metric="woe", metric_special="empirical", metric_missing="empirical"
    )

save_output(
    df=test_sample,
    output_type="PKL",
    output_name="df_test_post_binning",
    output_folder=output_day3
)

# %% APPLY MODEL
train_sample["intercept"] = 1
train_sample["TARGET_12M_pred"] = model.predict(train_sample[predictors])

test_sample["intercept"] = 1
test_sample["TARGET_12M_pred"] = model.predict(test_sample[predictors])

# %% TESTING SOMERS'D
somersd_train = test_somers_d(
    input_sample=train_sample, x_column=target_col, y_column=f"{target_col}_pred"
)
sd_overall = somersd_train.loc[0, "SD"]
somersd_test = test_somers_d(
    input_sample=test_sample, x_column=target_col, y_column=f"{target_col}_pred"
)

print(somersd_train)
print(somersd_test)

# %% SOMERS'D BY YEARS
def _somers_sd(df, target_col):
    return test_somers_d(df, x_column=target_col, y_column=f"{target_col}_pred").loc[0, "SD"]

def _by_year_stats(df, target_col, year_col="YEAR"):
    g = df.groupby(year_col, dropna=False, observed=True)
    try:
        sd = g.apply(lambda d: _somers_sd(d, target_col), include_groups=False)
    except TypeError:
        sd = g.apply(lambda d: _somers_sd(d, target_col))
    out = pd.concat(
        [sd.rename("SD"), g.size().rename("N"), g[target_col].sum().rename("Defaults")],
        axis=1
    ).reset_index()
    out["N"] = out["N"].astype(int)
    out["Defaults"] = out["Defaults"].astype(int)
    return out

def _overall_stats(df, target_col):
    return pd.DataFrame({
        "SD_overall": [_somers_sd(df, target_col)],
        "N_overall": [int(len(df))],
        "Defaults_overall": [int(df[target_col].sum())]
    })

# --- Build tables ----------------------------------------------------------
#VR: YEAR not in the table
train_year = _by_year_stats(train_sample, target_col, year_col="YEAR")
test_year  = _by_year_stats(test_sample,  target_col, year_col="YEAR")

# Merge per-year into one wide table
by_year = (
    train_year.rename(columns={"SD":"Train_SD","N":"Train_N","Defaults":"Train_Defaults"})
    .merge(test_year.rename(columns={"SD":"Test_SD","N":"Test_N","Defaults":"Test_Defaults"}),
           on="YEAR", how="outer")
    .sort_values("YEAR")
)

# Overall summary rows
overall = pd.concat([
    _overall_stats(train_sample, target_col).assign(Set="Train"),
    _overall_stats(test_sample,  target_col).assign(Set="Test"),
], ignore_index=True)

# Pretty print (optional rounding)
by_year["Train_SD"] = by_year["Train_SD"].round(6)
by_year["Test_SD"]  = by_year["Test_SD"].round(6)

overall[["SD_overall"]] = overall[["SD_overall"]].round(6)

print(by_year)
print(overall)



# %% ROC_CURVE
from sklearn.metrics import roc_curve, roc_auc_score

def plot_roc(df, y, yhat, label=""):
    fpr, tpr, _ = roc_curve(df[y], df[yhat])
    auc = roc_auc_score(df[y], df[yhat])
    ks = (tpr - fpr).max()
    import matplotlib.pyplot as plt
    plt.figure(figsize=(5,4))
    plt.plot(fpr, tpr, label=f"{label} AUC={auc:.3f}, KS={ks:.3f}")
    plt.plot([0,1],[0,1],'--', color="gray")
    plt.xlabel("FPR"); plt.ylabel("TPR"); plt.legend(); plt.tight_layout(); plt.show()
    return auc, ks

plot_roc(train_sample, target_col, f"{target_col}_pred", label="Train")
plot_roc(test_sample,  target_col, f"{target_col}_pred", label="Test")

# %% vif
from statsmodels.stats.outliers_influence import variance_inflation_factor

X = train_sample[predictors]

X_vif = X.drop(columns=["intercept"]).select_dtypes(include=["number"]).to_numpy()
vif = [variance_inflation_factor(X_vif, i) for i in range(X_vif.shape[1])]
vif_table = pd.DataFrame({"variable": X.drop(columns=["intercept"]).columns, "VIF": vif})
print(vif_table)

# %% Risk drivers stability
N_bootstraps = 1000

def simple_resample(input_sample, n):
    return resample(input_sample, n_samples=n, replace=True)

def regression_coeff(
    sample,
    predictors=predictors,
):
    # estimate regression
    logit_mod = sm.Logit(endog=sample[target_col], exog=sample[predictors])
    estimated_model = logit_mod.fit(disp=0)

    sample[f"{target_col}_pred"] = estimated_model.predict(sample[predictors])

  
    # Somer's D
    sd = test_somers_d(
        input_sample=sample,
        x_column=target_col,
        y_column=f"{target_col}_pred",
    ).loc[0, "SD"]

    return np.append(np.array(estimated_model.pvalues), sd)

def bootstrap(input_sample, sample_method=simple_resample, N_samples=1000):
    # sample size
    n = len(input_sample.index)
    resample_estimates = np.array(
        [regression_coeff(sample_method(input_sample, n)) for _ in range(N_samples)]
    )
    return resample_estimates

pvalues = bootstrap(
input_sample=train_sample, sample_method=simple_resample, N_samples=N_bootstraps
)

# pvalues shape: (N_bootstraps, n_predictors)
# toto pozriet
pval_df = pd.DataFrame(pvalues, columns=predictors + ["SomersD"])

summary = pd.DataFrame({
    "predictor": predictors,                              
    "times_sig":  (pval_df[predictors] < 0.05).sum().to_numpy(),
    "sig_share":  (pval_df[predictors] < 0.05).mean().to_numpy(),
})

summary = summary.round({"sig_share": 3})
print(summary)

# Histogram of Somers' D across bootstrap models
plt.figure(figsize=(6, 4))
plt.hist(pval_df["SomersD"], bins=20, edgecolor='black')
plt.xlabel("Somers' D value")
plt.ylabel("Number of bootstrap models")
plt.title("Distribution of Somers' D across bootstrap models")

# Somers' D of primary model 
plt.axvline(sd_overall, color='red', linestyle='-', linewidth=2,
            label="Train Somers' D")

plt.legend()
plt.grid(True, alpha=0.3)
plt.show()

# %%
def default_dist_plot(
    df: pd.DataFrame,
    *,
    score_col: str = "final_score",
    default_col: str = "TARGET_12M",
    n_bins: int = 15,
    quantile_bins: bool = True,
    top_n: int | None = None,        # keep only the first N LOWEST scores
):
    data = df[[score_col, default_col]].dropna().copy()
    data[default_col] = data[default_col].astype(int)

    # keep lowest scores first (lower is better)
    data = data.sort_values(score_col, ascending=True)
    if top_n is not None:
        data = data.head(top_n)

    # binning: left→right is low→high
    if quantile_bins:
        data["bin"], _edges = pd.qcut(data[score_col], q=n_bins, retbins=True, duplicates="drop")
    else:
        data["bin"], _edges = pd.cut(data[score_col], bins=n_bins, retbins=True, include_lowest=True)

    # ensure category order is low→high (left→right)
    ordered = sorted(data["bin"].cat.categories)  # low to high
    data["bin"] = data["bin"].cat.reorder_categories(ordered, ordered=True)

    # aggregate
    g = (data.groupby("bin")[default_col]
              .agg(Defaults="sum", Observations="count"))
    g["NonDefaults"] = g["Observations"] - g["Defaults"]
    g["DR"] = np.where(g["Observations"] > 0, g["Defaults"] / g["Observations"], np.nan)
    g = g.reset_index()

    # x positions + compact labels (bin centers)
    centers = 0.5 * (g["bin"].apply(lambda iv: iv.left).to_numpy()
                     + g["bin"].apply(lambda iv: iv.right).to_numpy())
    x = np.arange(len(g))
    xticklabels = [f"{c:.2f}" for c in centers]

    # plot
    fig, ax1 = plt.subplots(figsize=(11, 5.5))
    ax1.bar(x, g["NonDefaults"], width=0.85, label="Non-defaults",
            edgecolor="white", linewidth=0.5)
    ax1.bar(x, g["Defaults"], width=0.85, bottom=g["NonDefaults"], label="Defaults",
            edgecolor="white", linewidth=0.5)
    ax1.set_xlabel(f"{score_col} (low → high)")
    ax1.set_ylabel("Observations")
    ax1.set_xticks(x, xticklabels, rotation=0)
    ax1.grid(axis="y", linestyle=":", linewidth=0.8, alpha=0.6)
    for s in ("top", "right"): ax1.spines[s].set_visible(False)

    # DR line (black) on right axis
    ax2 = ax1.twinx()
    ax2.plot(x, g["DR"], color="black", marker="o", linewidth=1.8, label="Default rate")
    ax2.set_ylabel("Default rate")
    ax2.yaxis.set_major_formatter(PercentFormatter(1.0))
    ax2.set_ylim(0, max(0.001, np.nanmax(g["DR"]) * 1.25))

    # legend
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax1.legend(h1 + h2, l1 + l2, ncols=3, loc="upper center",
               bbox_to_anchor=(0.5, 1.12), frameon=False)

    plt.title("Score distribution (low → high) with defaults and default rate")
    plt.tight_layout()
    plt.show()

    return g

default_dist_plot(train_sample, score_col="TARGET_12M_pred", default_col="TARGET_12M", n_bins=20, top_n=4000)

# %%
# Parameters
PDO = 20
S0  = 200
O0  = 10  # good:bad odds at base

# Mapping constants
factor = PDO / np.log(2.0)
offset = S0 - factor * np.log(O0)

# PD ↔ score mappings
def pd_to_score(pd):
    odds_gb = (1 - pd) / pd
    return offset + factor * np.log(odds_gb)

def score_to_pd(score):
    return 1.0 / (1.0 + np.exp((score - offset) / factor))

# Compute scores
train_sample["SCORE"] = pd_to_score(train_sample["TARGET_12M_pred"])

# Histogram binning aligned to PDO
scores = train_sample["SCORE"].dropna()
bin_width = PDO
s_min = np.floor(scores.min() / bin_width) * bin_width
s_max = np.ceil(scores.max()  / bin_width) * bin_width
bin_edges = np.arange(s_min, s_max + bin_width, bin_width)

# Plot
plt.figure(figsize=(10, 4))
plt.hist(scores, bins=bin_edges, edgecolor="black", alpha=0.8)
plt.title("Score distribution with PDO grid")
plt.xlabel("Score")
plt.ylabel("Count")

# Vertical grid lines every PDO
for s in bin_edges:
    plt.axvline(s, color="gray", linewidth=0.7, alpha=0.5)

# Label PD at a few grid scores (e.g., every 2 PDOs)
y_top = plt.ylim()[1] * 0.9
for s in np.arange(s_min, s_max + 1, 2 * PDO):
    plt.text(s, y_top, f"PD~{score_to_pd(s)*100:.2f}%", rotation=90,
             va="top", ha="center", fontsize=8, color="gray")

plt.tight_layout()
plt.show()


# %%
def plot_score_hist_with_dr(df, score_col="SCORE", target_col="TARGET_12M",
                            bin_edges=None, bin_width=20, title="Score distribution with DR"):
    """
    Plot score histogram with per-bin default rate overlaid.

    Parameters
    ----------
    df : pd.DataFrame
        Data containing score and binary target.
    score_col : str
        Column name with the score.
    target_col : str
        Column name with the default flag (0/1).
    bin_edges : array-like or None
        If given, use these exact bin edges for both histogram and DR calc.
    bin_width : int
        If bin_edges is None, create edges with this fixed width.
    """
    d = df[[score_col, target_col]].dropna()
    scores = d[score_col].to_numpy()

    # Build bin edges if not provided (align to nice multiples of bin_width)
    if bin_edges is None:
        s_min = np.floor(scores.min() / bin_width) * bin_width
        s_max = np.ceil(scores.max() / bin_width) * bin_width
        bin_edges = np.arange(s_min, s_max + bin_width, bin_width)

    # Compute DR per bin using the SAME edges
    bins = pd.cut(d[score_col], bin_edges, include_lowest=True, right=False)
    dr_by_bin = d.groupby(bins, observed=True)[target_col].mean()

    # For plotting DR at bin centers
    centers = (bin_edges[:-1] + bin_edges[1:]) / 2
    # Align DR to edges order
    # (groupby(Categorical) returns index matching the interval order)
    dr_vals = dr_by_bin.to_numpy()

    # Plot
    fig, ax1 = plt.subplots(figsize=(10, 4))
    ax1.hist(scores, bins=bin_edges, edgecolor="black", alpha=0.8, label="Count")
    ax1.set_xlabel("Score")
    ax1.set_ylabel("Count")
    ax1.set_title(title)

    # Secondary axis for DR
    ax2 = ax1.twinx()
    ax2.plot(centers, dr_vals, marker="o", linestyle="--", label="DR per bin")
    ax2.set_ylabel("Default rate")
    ax2.yaxis.set_major_formatter(PercentFormatter(xmax=1.0))

    # Combined legend
    l1, lab1 = ax1.get_legend_handles_labels()
    l2, lab2 = ax2.get_legend_handles_labels()
    ax1.legend(l1 + l2, lab1 + lab2, loc="upper right")

    plt.tight_layout()
    plt.show()

# Example usage:
plot_score_hist_with_dr(train_sample, score_col="SCORE", target_col="TARGET_12M", bin_width=20)


# %% score_monotonicity

dr_vs_score = (
    train_sample.groupby("SCORE")
    .agg(  # average default rate
        DR=pd.NamedAgg(column="TARGET_12M", aggfunc="mean"),
        N_OBS=pd.NamedAgg(column="TARGET_12M", aggfunc="size"),
    )
    .reset_index()
    .sort_values("SCORE")
)

# determine monotonicity for each score
dr_vs_score[target_col + "_lag"] = dr_vs_score["DR"].shift(1)
dr_vs_score.loc[:, "EVALUATION"] = np.where(
    dr_vs_score.loc[:, "DR"] < dr_vs_score.loc[:, target_col + "_lag"],
    "RED",
    "GREEN",
)
# dr_vs_score[dr_vs_score["EVALUATION"] == "RED"]
print(dr_vs_score)

# %% Rating scale
# Generate geometric thresholds from params.
def geometric_thresholds(lower, upper, n_ratings):
    beta = np.log(upper / lower) / (n_ratings - 1)
    alfa = lower / np.exp(beta)
    pd_vals = alfa * np.exp(np.arange(1, n_ratings + 1) * beta)
    ups = np.sqrt(pd_vals[:-1] * pd_vals[1:])  
    return ups  # length n_ratings-1

thresholds = geometric_thresholds(lower=0.001, upper=0.8, n_ratings=7)

# ---- rating assignment: 1..N based on thresholds
def assign_ratings(p: pd.Series, thr: np.ndarray) -> pd.Series:
    """Assign 1..N ratings based on probability cutoffs."""
    return pd.Series(np.searchsorted(thr, p.to_numpy(), side="left") + 1, index=p.index)


train_sample["Rating"] = assign_ratings(train_sample["TARGET_12M_pred"], thresholds)

# --- summarize by rating ---
summary = (
    train_sample.groupby("Rating", as_index=False)
      .agg(
          Observations=(target_col, "count"),
          Defaults=(target_col, "sum"),
          mean_PD=("TARGET_12M_pred", "mean"),
        #   Mean_Score=("final_score", "mean")
      )
)
summary["DR"] = summary["Defaults"] / summary["Observations"]


def run_binomial_test(row):
    n = int(row["Observations"])
    k = int(row["Defaults"])
    p_hat = float(np.clip(row["mean_PD"], 0.0, 1.0))
    if k == 0:
        return np.nan
    return binomtest(k, n, p_hat, alternative="two-sided").pvalue

summary["p_value"] = summary.apply(run_binomial_test, axis=1)
summary["Significant?"] = summary["p_value"] < 0.05

print(summary)

# --- plot: histogram + 2 lines ---
fig, ax1 = plt.subplots(figsize=(8, 5))

# Bars (left axis)
ax1.bar(summary["Rating"], summary["Observations"], color="lightgray", label="Observations")
ax1.set_xlabel("Rating")
ax1.set_ylabel("Number of Observations", color="gray")
ax1.tick_params(axis="y", labelcolor="gray")

# Secondary axis for DR and PD
ax2 = ax1.twinx()
ax2.plot(summary["Rating"], summary["DR"], marker="o", label="Real DR", color="red")
ax2.plot(summary["Rating"], summary["mean_PD"], marker="o", label="Estimated PD", color="blue")
ax2.set_ylabel("Rate", color="black")
ax2.tick_params(axis="y", labelcolor="black")
ax2.legend(loc="upper left")

plt.title("Rating Performance: Observations, Real DR, and Estimated PD")
plt.tight_layout()
plt.show()

# %%