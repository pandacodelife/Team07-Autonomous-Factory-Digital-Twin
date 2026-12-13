# External Dataset Provenance & Quality Report

All external datasets are stored unchanged under `data/raw/<dataset_id>/`, strictly separated from Reference model outputs and OIP Live telemetry. No cross-dataset fabrication is performed.

| Dataset | Publisher / DOI | License | Files & SHA-256 | Real Profiled Summary | Intended Use |
|---|---|---|---|---|---|
| **AI4I 2020 Predictive Maintenance Dataset** | UCI ML Repository (Matzka, 2020) | CC BY 4.0 | `ai4i2020.csv` (`dc6630cd9b1f0f85...`) | 10,000 rows, 14 cols, 0 nulls, 339 failures (3.39%) | Leak-free logistic regression baseline (80/20 holdout, PR-AUC 0.3436, Recall 0.5588, Precision 0.2550). NOT OIP telemetry. |
| **Industrial Production Time-Series Dataset from a Beverage Bottling Line** | Zenodo `10.5281/zenodo.18146866` (David et al., 2026) | CC BY 4.0 | `production_raw.xlsx` (4 sheets) | 59 daily / 265 hourly rows; 226.09 monitored h, 102.25 operating h, 123.83 downtime h (45.23% efficiency, 412.16 gal/h mean) | Historical throughput & downtime profiling; beverage units preserved (NOT Team07 assembly counts). |
| **Dataset of Workers Operation Durations in Assembly Tasks** | Zenodo `10.5281/zenodo.15340717` (Lago Alvarez, 2025) | CC BY 4.0 | `CW1..CW4.csv`, `MW1..MW4.csv` (8 semicolon-delimited files) | 1,819 valid assembly cycles parsed from `H.MM.SS` timestamps | Task duration distributions & R6 >85% shift utilization sensitivity (anonymous workstation IDs). |

Full SHA-256 checksums for every file are recorded in `data/raw/download_manifest.json`.
