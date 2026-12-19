"""Keep the default API runtime database outside the checkout during tests."""
import atexit
import os
import tempfile
from pathlib import Path

_test_dir = tempfile.TemporaryDirectory(prefix="team07-tests-")
atexit.register(_test_dir.cleanup)
os.environ["TEAM07_DB_PATH"] = str(Path(_test_dir.name) / "runtime.db")


import shutil
import pytest


@pytest.fixture
def isolate_dataset_outputs(tmp_path, monkeypatch):
    """Do not regenerate versioned experiment artifacts while running tests."""
    from backend import datasets
    original_data = datasets.DATA_DIR
    data = tmp_path / "isolated-data"
    shutil.copytree(original_data / "raw", data / "raw")
    monkeypatch.setattr(datasets, "DATA_DIR", data)
