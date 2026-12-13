"""Local Team 07 command line."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["serve", "terminal", "verify", "reference", "doctor"])
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("Invalid port")
    os.environ["TEAM07_API_PORT"] = str(args.port)
    if args.command == "reference":
        from backend.analytics import run_all_reference_scenarios, run_paired_policy_comparison
        print(json.dumps({"reference": run_all_reference_scenarios(42), "paired": run_paired_policy_comparison()}, indent=2))
        return 0
    commands = {
        "serve": ["-m", "uvicorn", "backend.server:app", "--host", "127.0.0.1", "--port", str(args.port)],
        "terminal": ["terminal/tui.py", "--api", f"http://127.0.0.1:{args.port}"],
        "doctor": ["scripts/doctor.py"],
        "verify": ["-m", "pytest", "-q", "tests"],
    }
    return subprocess.run([sys.executable, *commands[args.command]], cwd=ROOT if args.command == "verify" else SRC).returncode

if __name__ == "__main__":
    raise SystemExit(main())
