"""Reproducible external dataset pipeline & experiment runner (DATASET_EXPERIMENT mode).

Strict provenance & separation:
- External datasets are NEVER mixed into a fictional common factory history and NEVER presented as OIP telemetry.
- Raw source files are preserved unchanged under data/raw/<dataset_id>/.
- Cleaned normalized tables and quality reports are written to data/processed/.
- Experiment outputs are written to data/experiments/.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .config import DATA_DIR
from .reference_engine import compute_worker_utilization


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _parse_hmmss_to_min(val: Any) -> float | None:
    if pd.isna(val):
        return None
    s = str(val).strip()
    if not s:
        return None
    parts = s.split(".")
    if len(parts) != 3:
        return None
    try:
        h, m, sec = int(parts[0]), int(parts[1]), int(parts[2])
        return round((h * 3600 + m * 60 + sec) / 60.0, 4)
    except ValueError:
        return None


def run_ai4i_experiment(raw_dir: Path, out_dir: Path, seed: int = 42, *, output_root: Path | None = None) -> dict[str, Any]:
    """Profile AI4I 2020 and evaluate a leak-free logistic regression baseline on 80/20 holdout."""
    csv_path = raw_dir / "ai4i_2020" / "ai4i2020.csv"
    if not csv_path.is_file():
        return {"dataset_id": "ai4i_2020", "status": "MISSING_RAW_FILE", "path": str(csv_path)}

    df = pd.read_csv(csv_path)
    sha = _sha256_file(csv_path)
    nulls = {col: int(cnt) for col, cnt in df.isna().sum().items()}
    pos_count = int(df["Machine failure"].sum())
    neg_count = int(len(df) - pos_count)

    # Save cleaned normalized subset (preserving raw units)
    norm_df = pd.DataFrame({
        "source_id": "ai4i_2020",
        "source_row": df["UDI"],
        "product_type": df["Type"],
        "air_temp_K": df["Air temperature [K]"],
        "process_temp_K": df["Process temperature [K]"],
        "rotational_speed_rpm": df["Rotational speed [rpm]"],
        "torque_Nm": df["Torque [Nm]"],
        "tool_wear_min": df["Tool wear [min]"],
        "machine_failure": df["Machine failure"],
        "provenance": "UCI AI4I 2020 (Matzka, 2020, CC BY 4.0) - synthetic maintenance benchmark",
    })
    proc_path = (output_root or DATA_DIR) / "processed" / "ai4i_2020_normalized.csv"
    proc_path.parent.mkdir(parents=True, exist_ok=True)
    norm_df.to_csv(proc_path, index=False)

    # Inference-available features ONLY (exclude UDI, Product ID, and failure mode leakage columns TWF/HDF/PWF/OSF/RNF)
    feat_cols = [
        "Air temperature [K]",
        "Process temperature [K]",
        "Rotational speed [rpm]",
        "Torque [Nm]",
        "Tool wear [min]",
    ]
    X_num = df[feat_cols].to_numpy(dtype=np.float64)
    type_L = (df["Type"] == "L").to_numpy(dtype=np.float64).reshape(-1, 1)
    type_M = (df["Type"] == "M").to_numpy(dtype=np.float64).reshape(-1, 1)
    X = np.hstack([X_num, type_L, type_M])
    y = df["Machine failure"].to_numpy(dtype=np.int64)

    # Stratified 80/20 split with fixed seed
    rng = np.random.default_rng(seed)
    pos_idx = np.where(y == 1)[0]
    neg_idx = np.where(y == 0)[0]
    rng.shuffle(pos_idx)
    rng.shuffle(neg_idx)
    p_cut = int(0.8 * len(pos_idx))
    n_cut = int(0.8 * len(neg_idx))
    train_idx = np.concatenate([pos_idx[:p_cut], neg_idx[:n_cut]])
    test_idx = np.concatenate([pos_idx[p_cut:], neg_idx[n_cut:]])

    mean = X[train_idx].mean(axis=0)
    std = X[train_idx].std(axis=0) + 1e-8
    X_tr = (X[train_idx] - mean) / std
    X_te = (X[test_idx] - mean) / std
    y_tr = y[train_idx]
    y_te = y[test_idx]

    # Class-balanced L2-regularized logistic regression via gradient descent
    w = np.zeros(X_tr.shape[1], dtype=np.float64)
    b = 0.0
    pos_weight = len(y_tr) / (2.0 * max(1, y_tr.sum()))
    neg_weight = len(y_tr) / (2.0 * max(1, (1 - y_tr).sum()))
    sample_w = np.where(y_tr == 1, pos_weight, neg_weight)
    lr = 0.15
    l2 = 0.01
    for _ in range(400):
        z = np.clip(X_tr @ w + b, -30.0, 30.0)
        p = 1.0 / (1.0 + np.exp(-z))
        err = (p - y_tr) * sample_w
        gw = (X_tr.T @ err) / len(y_tr) + l2 * w
        gb = float(err.mean())
        w -= lr * gw
        b -= lr * gb

    probs = 1.0 / (1.0 + np.exp(-np.clip(X_te @ w + b, -30.0, 30.0)))
    threshold = 0.70
    preds = (probs >= threshold).astype(np.int64)
    tp = int(((preds == 1) & (y_te == 1)).sum())
    fp = int(((preds == 1) & (y_te == 0)).sum())
    tn = int(((preds == 0) & (y_te == 0)).sum())
    fn = int(((preds == 0) & (y_te == 1)).sum())
    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    # Average precision (PR-AUC)
    order = np.argsort(-probs)
    y_sorted = y_te[order]
    cum_tp = np.cumsum(y_sorted)
    ranks = np.arange(1, len(y_sorted) + 1)
    prec_at_k = cum_tp / ranks
    pr_auc = float((prec_at_k * y_sorted).sum() / max(1, y_te.sum()))

    result = {
        "dataset_id": "ai4i_2020",
        "title": "AI4I 2020 Predictive Maintenance Dataset",
        "license": "CC BY 4.0",
        "provenance": "UCI ML Repository (Matzka, 2020) — synthetic maintenance research benchmark; NOT OIP telemetry.",
        "file_sha256": sha,
        "rows": int(len(df)),
        "columns": list(df.columns),
        "missing_values": nulls,
        "class_balance": {"failures": pos_count, "healthy": neg_count, "failure_rate_pct": round(pos_count / len(df) * 100.0, 2)},
        "model_experiment": {
            "model": "Class-weighted L2 Logistic Regression (NumPy)",
            "seed": seed,
            "split": "80/20 stratified holdout",
            "features_used": feat_cols + ["Type_L", "Type_M"],
            "excluded_leakage_columns": ["UDI", "Product ID", "TWF", "HDF", "PWF", "OSF", "RNF"],
            "decision_threshold": threshold,
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1": round(f1, 4),
            "pr_auc": round(pr_auc, 4),
            "confusion_matrix": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
        },
        "processed_file": str(proc_path.relative_to(DATA_DIR.parent)) if proc_path.is_relative_to(DATA_DIR.parent) else str(proc_path),
    }
    (out_dir / "ai4i_2020_experiment.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def run_bottling_experiment(raw_dir: Path, out_dir: Path, *, output_root: Path | None = None) -> dict[str, Any]:
    """Profile Beverage Bottling Line production and downtime dataset preserving native beverage units."""
    xlsx_path = raw_dir / "beverage_bottling" / "production_raw.xlsx"
    if not xlsx_path.is_file():
        return {"dataset_id": "beverage_bottling", "status": "MISSING_RAW_FILE", "path": str(xlsx_path)}

    sha = _sha256_file(xlsx_path)
    with pd.ExcelFile(xlsx_path) as xl:
        sheets = list(xl.sheet_names)
        daily = pd.read_excel(xl, sheet_name="daily_operation_summary")
        hourly = pd.read_excel(xl, sheet_name="hourly_operation_breakdown")

    # Preserve zero production as valid downtime (not missing data)
    total_monitored_h = float(hourly["monitored_time_h"].fillna(0).sum())
    total_operating_h = float(hourly["operation_time_h"].fillna(0).sum())
    total_downtime_h = float(hourly["downtime_h"].fillna(0).sum())
    downtime_fraction_pct = (total_downtime_h / total_monitored_h * 100.0) if total_monitored_h > 0 else 0.0
    mean_efficiency_pct = (total_operating_h / total_monitored_h * 100.0) if total_monitored_h > 0 else 0.0

    # Save normalized daily table
    norm_daily = pd.DataFrame({
        "source_id": "beverage_bottling",
        "source_row": np.arange(1, len(daily) + 1),
        "record_date": daily["date"].astype(str),
        "product_type_liters": daily["product_type_l"],
        "production_units_bottles": daily["production_units"],
        "liters_produced": daily["liters_produced"],
        "gallons_per_hour": daily["gallons_per_hour"],
        "monitored_min": (daily["monitored_time_dec"] * 60.0).round(2),
        "operating_min": (daily["operation_time_dec"] * 60.0).round(2),
        "downtime_min": (daily["pause_time_dec"] * 60.0).round(2),
        "efficiency": daily["efficiency"].round(4),
        "provenance": "Zenodo 18146866 (David, Monson, Soares Junior, 2026, CC BY 4.0) - real beverage line",
    })
    proc_path = (output_root or DATA_DIR) / "processed" / "beverage_bottling_daily_normalized.csv"
    proc_path.parent.mkdir(parents=True, exist_ok=True)
    norm_daily.to_csv(proc_path, index=False)

    result = {
        "dataset_id": "beverage_bottling",
        "title": "Industrial Production Time-Series Dataset from a Beverage Bottling Line",
        "doi": "10.5281/zenodo.18146866",
        "license": "CC BY 4.0",
        "provenance": "Real 2022-2023 beverage bottling line; beverage units preserved (NOT Team07 motor/assembly counts).",
        "file_sha256": sha,
        "sheets": sheets,
        "daily_rows": int(len(daily)),
        "hourly_rows": int(len(hourly)),
        "summary_metrics": {
            "total_monitored_hours": round(total_monitored_h, 2),
            "total_operating_hours": round(total_operating_h, 2),
            "total_downtime_hours": round(total_downtime_h, 2),
            "aggregate_efficiency_pct": round(mean_efficiency_pct, 2),
            "aggregate_downtime_fraction_pct": round(downtime_fraction_pct, 2),
            "mean_daily_gallons_per_hour": round(float(daily["gallons_per_hour"].mean()), 2),
            "total_bottles_produced": int(daily["production_units"].sum()),
        },
        "processed_file": str(proc_path.relative_to(DATA_DIR.parent)) if proc_path.is_relative_to(DATA_DIR.parent) else str(proc_path),
    }
    (out_dir / "beverage_bottling_experiment.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def run_workers_experiment(raw_dir: Path, out_dir: Path, *, output_root: Path | None = None) -> dict[str, Any]:
    """Parse semicolon-delimited H.MM.SS assembly worker durations (CW1-4, MW1-4) and evaluate R6 >85% sensitivity."""
    wrk_dir = raw_dir / "workers_assembly"
    csv_files = sorted(wrk_dir.glob("*.csv"))
    if not csv_files:
        return {"dataset_id": "workers_assembly", "status": "MISSING_RAW_FILES", "path": str(wrk_dir)}

    records = []
    file_hashes = {}
    station_stats = []
    for f in csv_files:
        file_hashes[f.name] = _sha256_file(f)
        df = pd.read_csv(f, sep=";")
        cols = [c.strip() for c in df.columns]
        df.columns = cols
        durations = []
        if "Grab" in cols and "End" in cols:
            mode_type = "collaborative"
            for idx, row in df.iterrows():
                t0 = _parse_hmmss_to_min(row["Grab"])
                t1 = _parse_hmmss_to_min(row["End"])
                if t0 is not None and t1 is not None and t1 > t0:
                    dur = round(t1 - t0, 4)
                    durations.append(dur)
                    records.append({
                        "source_id": "workers_assembly",
                        "source_file": f.name,
                        "source_row": int(idx) + 1,
                        "worker_id": f.stem,
                        "workstation_type": mode_type,
                        "task_duration_min": dur,
                        "provenance": "Zenodo 15340717 (Lago Alvarez, 2025, CC BY 4.0) - anonymous assembly task timings",
                    })
        elif "Start" in cols and "Stop" in cols:
            mode_type = "manual"
            for idx, row in df.iterrows():
                t0 = _parse_hmmss_to_min(row["Start"])
                t1 = _parse_hmmss_to_min(row["Stop"])
                if t0 is not None and t1 is not None and t1 > t0:
                    dur = round(t1 - t0, 4)
                    durations.append(dur)
                    records.append({
                        "source_id": "workers_assembly",
                        "source_row": int(idx) + 1,
                        "source_file": f.name,
                        "worker_id": f.stem,
                        "workstation_type": mode_type,
                        "task_duration_min": dur,
                        "provenance": "Zenodo 15340717 (Lago Alvarez, 2025, CC BY 4.0) - anonymous assembly task timings",
                    })
        else:
            mode_type = "unknown"

        if durations:
            arr = np.array(durations, dtype=np.float64)
            # Evaluate R6 utilization if this workstation handles 240 tasks in a 480-min shift
            sim_busy = float(arr.mean() * 240.0)
            r6_eval = compute_worker_utilization(min(480.0, sim_busy), 480.0)
            station_stats.append({
                "workstation_id": f.stem,
                "type": mode_type,
                "valid_cycles": len(durations),
                "mean_duration_min": round(float(arr.mean()), 3),
                "median_duration_min": round(float(np.median(arr)), 3),
                "p90_duration_min": round(float(np.percentile(arr, 90)), 3),
                "std_duration_min": round(float(arr.std()), 3),
                "shift_240_task_utilization_pct": r6_eval["utilization_pct"],
                "shift_240_task_review_flag": r6_eval["review_flag"],
            })

    proc_path = (output_root or DATA_DIR) / "processed" / "workers_assembly_normalized.csv"
    proc_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(records).to_csv(proc_path, index=False)

    result = {
        "dataset_id": "workers_assembly",
        "title": "Dataset of Workers Operation Durations in Assembly Tasks",
        "doi": "10.5281/zenodo.15340717",
        "license": "CC BY 4.0",
        "provenance": "External appliance assembly study (anonymous workstation IDs CW1-4, MW1-4); NOT Team07 worker measurements.",
        "file_count": len(csv_files),
        "total_valid_cycles": len(records),
        "file_sha256": file_hashes,
        "workstation_summary": station_stats,
        "processed_file": str(proc_path.relative_to(DATA_DIR.parent)) if proc_path.is_relative_to(DATA_DIR.parent) else str(proc_path),
    }
    (out_dir / "workers_assembly_experiment.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def run_all_dataset_experiments(*, output_root: Path | None = None) -> dict[str, Any]:
    raw_dir = DATA_DIR / "raw"
    out_dir = (output_root or DATA_DIR) / "experiments"
    out_dir.mkdir(parents=True, exist_ok=True)

    ai4i = run_ai4i_experiment(raw_dir, out_dir, output_root=output_root)
    bottling = run_bottling_experiment(raw_dir, out_dir, output_root=output_root)
    workers = run_workers_experiment(raw_dir, out_dir, output_root=output_root)

    summary = {
        "mode": "DATASET_EXPERIMENT",
        "provenance_notice": (
            "External public research datasets kept strictly separate from Reference model outputs "
            "and OIP Live telemetry. No cross-dataset fabrication."
        ),
        "datasets": {
            "ai4i_2020": ai4i,
            "beverage_bottling": bottling,
            "workers_assembly": workers,
        },
    }
    (out_dir / "all_dataset_experiments.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary
