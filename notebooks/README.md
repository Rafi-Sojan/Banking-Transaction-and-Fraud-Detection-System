# PaySim Analysis Notebooks

This folder contains an executed, reproducible analysis of the project's local
PaySim dataset. Run the notebooks in order:

1. `01_eda.ipynb` — full-dataset validation, class balance, transaction types,
   amount distributions, and time trends.
2. `02_preprocessing_feature_extraction.ipynb` — leakage-safe preprocessing,
   temporal split profile, one-hot feature extraction, and model coefficients.
3. `03_baseline_model_testing.ipynb` — later-period comparison of the saved
   project Logistic Regression model, sampled Logistic Regression, Decision
   Tree, Random Forest, and a majority-class control; saves validation and test
   predictions.
4. `04_validation_confusion_graphs.ipynb` — validation threshold selection,
   test metrics, confusion matrices, threshold curves, PR/ROC curves, and
   accuracy comparison.

## Environment and inputs

The notebooks reuse the project's ML feature contract and training code. They
expect these local, Git-ignored inputs:

- `ml/data/raw/PS_20174392719_1491204439457_log.csv`
- `ml/models/paysim-baseline.joblib`
- `ml/models/paysim-baseline.json`

Install the notebook dependencies from the repository root:

```powershell
python -m venv notebooks\.venv
.\notebooks\.venv\Scripts\python.exe -m pip install -r notebooks\requirements.txt
```

Start JupyterLab from the repository root so relative paths resolve:

```powershell
.\notebooks\.venv\Scripts\jupyter.exe lab
```

If the local model bundle is missing, create it first using the training steps
in `ml/README.md`. The raw data and model are intentionally excluded from Git.

## Saved results

Executed cell outputs are retained in each `.ipynb`. CSV and JSON summaries,
validation/test predictions without account identifiers, confusion matrices,
classification metrics, feature schema, and all generated figures are also
saved under `notebooks/results/`. The full raw CSV is read in place and is not
copied into this folder.

The project baseline is evaluated with a chronological train/validation/test
split. The validation period selects its threshold; the later test period is
reserved for reporting. The three comparator estimators are trained on a
deterministic 250,000-row sample from the training period and use the saved
feature preprocessor. Their results are useful as baseline comparisons, but
their training sample is smaller than the saved project model's full training
period. Accuracy is reported alongside precision, recall, F1, PR-AUC, ROC-AUC,
specificity, balanced accuracy, and confusion counts because fraud is rare.
