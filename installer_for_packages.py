"""
install_packages.py
Install a set of Python libraries.
Run with:  python install_packages.py
"""

import subprocess
import sys
from pathlib import Path

# ---- Data & Numerical Computing ----
data_packages = [
    "numpy",
    "pandas",
    "scipy",
    "pytz",
    "python-dateutil",
    "pandasql",
    "optbinning",
    "phik",
    "missingno",
    "category-encoders",
    "chardet",
    "colour",
    "packaging",
    "pyrsistent",
    "Pympler",
    "tables",
    "styleframe",
    "openpyxl",
    "xlrd",
    "XlsxWriter",
    "pandoc",
    "pathlib",
    "imagesize",
    "tqdm",
    "polars",
    "pyarrow",
    "fastparquet",
    "saspy",
    "python-dotenv",
]

# ---- Visualization ----
viz_packages = [
    "matplotlib",
    "seaborn",
    "geopandas",
    "pypalettes",
    "plotnine",
    "pillow",
    "scikit-plot",
    "cycler",
    "graphviz",
    "datashader",
    "matplotlib-inline",
]

# ---- Machine Learning / Optimization ----
ml_packages = [
    "scikit-learn",
  #  "scikit-learn-intelex",
    "tensorflow",
    "xgboost",
    "shap",
    "cvxpy",
    "osqp",
    "scs",
    "patsy",
    "scorecardpy",
    "mlxtend",
]

# ---- Development / Utilities ----
dev_packages = [
    "black",
    "autopep8",
    "numpydoc",
    "pylint",
    "ipython",
    "python-docx",
    "prompt-toolkit",
    "pip",
    "ortools",
    "pyinstaller",
    "pyodbc"
]

# ---- Jupyter / Interactive ----
jupyter_packages = [
    "jupyterlab",
    "notebook",
    "jupyter-client",
    "ipykernel",
    "nbconvert",
    "jupyter-console",
]

# Combine all groups
packages = sorted(set(
    data_packages
    + viz_packages
    + ml_packages
    + dev_packages
    + jupyter_packages
))

def run(cmd):
    """Run a shell command and stream its output live."""
    print(f"\n$ {' '.join(cmd)}")
    subprocess.check_call(cmd)

def main():
    # 1) Upgrade pip itself
    run([sys.executable, "-m", "pip", "install", "--upgrade", "pip"])

    # 2) Install grouped packages
    for pkg in packages:
        run([sys.executable, "-m", "pip", "install", pkg])

    # 3) Write snapshot of installed versions
    req_file = Path(__file__).with_name("requirements_snapshot.txt")
    with req_file.open("w") as f:
        subprocess.run([sys.executable, "-m", "pip", "freeze"], stdout=f)
    print(f"\nPinned versions written to {req_file}")

if __name__ == "__main__":
    main()
