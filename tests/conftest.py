"""Keep the default API runtime database outside the checkout during tests."""
import atexit
import os
import tempfile
from pathlib import Path

_test_dir = tempfile.TemporaryDirectory(prefix="team07-tests-")
atexit.register(_test_dir.cleanup)
os.environ["TEAM07_DB_PATH"] = str(Path(_test_dir.name) / "runtime.db")
