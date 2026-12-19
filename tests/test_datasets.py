"""External Public Dataset Pipeline & Reproducibility Tests."""
from __future__ import annotations

import shutil
from pathlib import Path

from backend.config import DATA_DIR
from backend.datasets import run_all_dataset_experiments


def test_all_three_public_datasets_integrated(tmp_path, monkeypatch):
    from backend import datasets
    data = tmp_path / "data"
    shutil.copytree(DATA_DIR / "raw", data / "raw")
    monkeypatch.setattr(datasets, "DATA_DIR", data)
    res = run_all_dataset_experiments()
    assert res["mode"] == "DATASET_EXPERIMENT"
    ds = res["datasets"]

    # 1. AI4I 2020
    ai = ds["ai4i_2020"]
    assert ai["rows"] == 10000
    assert ai["class_balance"]["failures"] == 339
    assert len(ai["file_sha256"]) == 64
    assert 0.0 < ai["model_experiment"]["pr_auc"] <= 1.0
    assert "TWF" in ai["model_experiment"]["excluded_leakage_columns"]
    assert (data.parent / ai["processed_file"]).is_file()

    # 2. Beverage Bottling Line
    bot = ds["beverage_bottling"]
    assert bot["daily_rows"] == 59
    assert bot["hourly_rows"] == 265
    assert bot["summary_metrics"]["total_monitored_hours"] > 0
    assert (data.parent / bot["processed_file"]).is_file()

    # 3. Workers Assembly Tasks
    wrk = ds["workers_assembly"]
    assert wrk["file_count"] == 8
    assert wrk["total_valid_cycles"] > 500
    assert len(wrk["workstation_summary"]) == 8
    assert (data.parent / wrk["processed_file"]).is_file()


def test_runtime_dataset_refresh_preserves_versioned_outputs(tmp_path, monkeypatch):
    from backend import datasets
    from backend.database import RuntimeDatabase
    from backend.runtime import RuntimeManager
    data = tmp_path / 'data'
    shutil.copytree(DATA_DIR / 'raw', data / 'raw')
    monkeypatch.setattr(datasets, 'DATA_DIR', data)
    runtime = RuntimeManager(RuntimeDatabase(data / 'live' / 'runtime.db'))
    try:
        result = runtime.get_datasets(refresh=True)
        assert result['datasets']['ai4i_2020']['rows'] == 10000
        assert not (data / 'processed').exists()
        assert not (data / 'experiments').exists()
        assert (data / 'live' / 'dataset_cache' / 'experiments' / 'all_dataset_experiments.json').is_file()
    finally:
        runtime.shutdown()
