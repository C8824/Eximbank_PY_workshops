# %%
# # PERFORMANCE LAB: VECTORIZATION, CHUNKING, PARQUET, POLARS

# %%
import os
import sys
import time
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import output_day4
import polars as pl

# -------------------------
# CONFIG
# -------------------------
os.makedirs(output_day4, exist_ok=True)

parquet_path = os.path.join(output_day4, "data.parquet")
csv_path     = os.path.join(output_day4, "data.csv")

n_rows     = 2_000_000                           # dataset size for experiments
n_cats     = 12                                  # number of categories
chunk_size = 200_000                             # chunk size for streaming CSV
seed       = 42                                  # reproducibility

# %% TIMER (GROUPED + ENGINE TAGS)
timings = []  # collects {"category","engine","label","secs"}

def timer(label, category, engine="pandas"):
    start = time.perf_counter()
    def end():
        secs = time.perf_counter() - start
        timings.append({"category": category, "engine": engine, "label": label, "secs": secs})
        print(f"[{category} | {engine}] {label}: {secs:.3f} s")
    return end

# %% 1) GENERATE DUMMY DATA
np.random.seed(seed)
end = timer("generate data (pandas)", category="data_gen", engine="pandas")
cats = [f"C{c:02d}" for c in range(1, n_cats + 1)]
df = pd.DataFrame({
    "id": np.arange(n_rows, dtype=np.int64),
    "category": np.random.choice(cats, size=n_rows),
    "x": np.random.lognormal(mean=0.0, sigma=1.0, size=n_rows),
    "y": np.random.normal(loc=0.0, scale=1.0, size=n_rows),
})
end()
df.head()

# (Optional micro-optimization)
# df["category"] = df["category"].astype("category")   # less memory, faster groupby


# %% 2A) PLAIN PYTHON LOOP (BASELINE)
end = timer("compute score: plain loop", category="compute", engine="python-loop")
score_loop = np.empty(len(df), dtype=np.float64)       # preallocate result array
xv, yv = df["x"].to_numpy(), df["y"].to_numpy()        # avoid Series access inside loop
for i in range(len(df)):                               # slow on purpose (baseline)
    score_loop[i] = np.log1p(xv[i]) * np.sqrt(abs(yv[i]))
df["score_loop"] = score_loop
end()

# %% 2B) PANDAS .APPLY (ROW-WISE)
def score_row(row):
    return np.log1p(row.x) * np.sqrt(abs(row.y))

end = timer("compute score: df.apply(axis=1)", category="compute", engine="pandas-apply")
df["score_apply"] = df.apply(score_row, axis=1)        # easier to write, still slow
end()

# %% 2C) NUMPY VECTORIZED (FAST)
end = timer("compute score: vectorized", category="compute", engine="numpy")
df["score_vec"] = np.log1p(df["x"].to_numpy()) * np.sqrt(np.abs(df["y"].to_numpy()))
end()

# %% 2D) QUICK GROUPED VIEW (PANDAS)
end = timer("groupby on vectorized df", category="compute", engine="pandas")
out_df = (
    df.groupby("category", observed=True)              # observed=True avoids empty categories
      .agg(x_mean=("x","mean"),
           y_mean=("y","mean"),
           score_mean=("score_vec","mean"),
           n_obs=("id","size"))
      .reset_index()
      .sort_values("category")
)
end()
out_df.head()

# %% 3) SAVE: CSV & PARQUET (ALWAYS TIME + OVERWRITE)
def disk_warmup(tmp_dir: str):
    """write tiny files once to warm up filesystem caches; not timed, then delete."""
    tiny = pd.DataFrame({"a": [1, 2, 3], "b": [0.1, 0.2, 0.3]})
    tmp_parq = os.path.join(tmp_dir, "_warmup.parquet")
    tmp_csv  = os.path.join(tmp_dir, "_warmup.csv")
    try:
        tiny.to_parquet(tmp_parq, index=False, compression="zstd")
        tiny.to_csv(tmp_csv, index=False)
    finally:
        for p in (tmp_parq, tmp_csv):
            try:
                os.remove(p)
            except OSError:
                pass

# warm up disk once (not timed)
disk_warmup(output_day4)

end = timer("write parquet (zstd)", category="io_write", engine="pandas")
df.to_parquet(parquet_path, index=False, compression="zstd")
end()


# SNAPPY: FAST WRITES, LARGER FILES
# GZIP: SMALLER FILES, SLOWER
# ZSTD: GOOD BALANCE (DEFAULT HERE)
# BROTLI: VERY SMALL, BUT SLOW; ARCHIVAL USE

end = timer("write csv", category="io_write", engine="pandas")
df.to_csv(csv_path, index=False)
end()

# %% 3B) FILE SIZE CHECK
def human_size(nbytes: int) -> str:
    for unit in ("B","KB","MB","GB","TB"):
        if nbytes < 1024:
            return f"{nbytes:.1f} {unit}"
        nbytes /= 1024
    return f"{nbytes:.1f} PB"

if os.path.exists(csv_path):
    print("[file size] csv    :", human_size(os.path.getsize(csv_path)))
if os.path.exists(parquet_path):
    print("[file size] parquet:", human_size(os.path.getsize(parquet_path)))

# %% 4) CHUNKED CSV PROCESSING
# NOTE: to get CORRECT final means across chunks, aggregate SUMS & COUNTS per chunk
# and compute the mean at the very end. Averaging the per-chunk means is biased
# when chunks differ in size.

def agg_chunk(gb):
    """Return per-category sums & counts (not means)."""
    return (gb.agg(x_sum=("x","sum"),
                   y_sum=("y","sum"),
                   score_sum=("score","sum"),
                   n_obs=("id","size"))
              .reset_index())

end = timer("chunked csv: compute + group (correct)", category="chunking", engine="pandas")
parts = []
for chunk in pd.read_csv(csv_path, chunksize=chunk_size):
    s = np.log1p(chunk["x"].to_numpy()) * np.sqrt(np.abs(chunk["y"].to_numpy()))
    chunk["score"] = s
    parts.append(
        agg_chunk(chunk.groupby("category", observed=True))
    )

# combine partial sums, then compute final means once
agg_csv = (
    pd.concat(parts, ignore_index=True)
      .groupby("category", observed=True)
      .agg(x_sum=("x_sum","sum"),
           y_sum=("y_sum","sum"),
           score_sum=("score_sum","sum"),
           n_obs=("n_obs","sum"))
      .reset_index()
)
agg_csv["x_mean"]     = agg_csv["x_sum"]     / agg_csv["n_obs"]
agg_csv["y_mean"]     = agg_csv["y_sum"]     / agg_csv["n_obs"]
agg_csv["score_mean"] = agg_csv["score_sum"] / agg_csv["n_obs"]
agg_csv = agg_csv[["category","x_mean","y_mean","score_mean","n_obs"]].sort_values("category")
end()
agg_csv.head()


# %% 5a) PARQUET + PANDAS (FAST IO)
end = timer("read parquet", category="io_read", engine="pandas")
df_parq = pd.read_parquet(parquet_path)
end()

end = timer("compute + groupby parq", category="groupby", engine="pandas")
df_parq["score"] = np.log1p(df_parq["x"].to_numpy()) * np.sqrt(np.abs(df_parq["y"].to_numpy()))
agg_parq = (
    df_parq.groupby("category", observed=True)
           .agg(x_mean=("x","mean"),
                y_mean=("y","mean"),
                score_mean=("score","mean"),
                n_obs=("id","size"))
           .reset_index()
           .sort_values("category")
)
end()
agg_parq.head()

# %% 5b) csv + PANDAS
end = timer("read csv", category="io_read", engine="pandas")
df_csv = pd.read_csv(csv_path)
end()

end = timer("compute + groupby csv", category="groupby", engine="pandas")
df_csv["score"] = np.log1p(df_csv["x"].to_numpy()) * np.sqrt(np.abs(df_csv["y"].to_numpy()))
agg_csv = (
    df_csv.groupby("category", observed=True)
           .agg(x_mean=("x","mean"),
                y_mean=("y","mean"),
                score_mean=("score","mean"),
                n_obs=("id","size"))
           .reset_index()
           .sort_values("category")
)
end()
agg_csv.head()


# %% 6) POLARS — EAGER, LAZY, STREAMING
# EAGER: load entire file; compute in memory
end = timer("read parquet", category="io_read", engine="polars-eager")
pl_df = pl.read_parquet(parquet_path)
end()

end = timer("compute + groupby", category="groupby", engine="polars-eager")
pl_out_eager = (
    pl_df
    .with_columns(
        score = pl.col("x").log1p() * pl.col("y").abs().sqrt()
    )
    .group_by("category")
    .agg(
        x_mean = pl.col("x").mean(),
        y_mean = pl.col("y").mean(),
        score_mean = pl.col("score").mean(),
        n_obs = pl.len()
    )
    .sort("category")
)
end()
print(pl_out_eager.head(3))

# LAZY: build a query plan; read only needed columns (projection + predicate pushdown)
end = timer("compute + groupby (lazy collect)", category="groupby", engine="polars-lazy")
pl_out_lazy = (
    pl.scan_parquet(parquet_path)                   # lazy scan (no data read yet)
      .select(["category", "x", "y"])               # only these columns will be read
      .with_columns(
          score = pl.col("x").log1p() * pl.col("y").abs().sqrt()
      )
      .group_by("category")
      .agg(
          x_mean = pl.col("x").mean(),
          y_mean = pl.col("y").mean(),
          score_mean = pl.col("score").mean(),
          n_obs = pl.len()
      )
      .sort("category")
      .collect()                                    # execute the optimized plan
)
end()
print(pl_out_lazy.head(3))

# LAZY + STREAMING: process row-groups in batches (lower memory peak)
end = timer("compute + groupby (lazy streaming)", category="groupby", engine="polars-stream")
pl_out_stream = (
    pl.scan_parquet(parquet_path)
      .select(["category", "x", "y"])
      .with_columns(
          score = pl.col("x").log1p() * pl.col("y").abs().sqrt()
      )
      .group_by("category")
      .agg(
          x_mean = pl.col("x").mean(),
          y_mean = pl.col("y").mean(),
          score_mean = pl.col("score").mean(),
          n_obs = pl.len()
      )
      .sort("category")
      .collect(streaming=True)                       # streaming execution
)
end()
print(pl_out_stream.head(3))

# %% FINAL SUMMARY (GROUPED COMPARISON)
if timings:
    df_timings = pd.DataFrame(timings)

    print("\n=== details (sorted within category) ===")
    for cat, sub in df_timings.groupby("category"):
        sub = sub.sort_values("secs")
        print(f"\n[{cat}]")
        for _, r in sub.iterrows():
            print(f"  • {r['engine']:<15} {r['label']:<40} {r['secs']:.3f} s")
else:
    print("no timings recorded.")

# %%