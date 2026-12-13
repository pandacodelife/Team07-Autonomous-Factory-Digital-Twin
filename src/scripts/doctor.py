#!/usr/bin/env python3
"""TEAM07 Hardware, Python, Port, and OIP Live Link Diagnostics."""
from __future__ import annotations
import json, os, platform, shutil, socket, subprocess, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def check_port(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0

def detect_gpu() -> str:
    try:
        out = subprocess.check_output(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"], stderr=subprocess.DEVNULL, timeout=3)
        return out.decode().strip()
    except Exception:
        return "Not detected via nvidia-smi (headless or non-NVIDIA environment)"

def main() -> int:
    disk = shutil.disk_usage(str(ROOT))
    report = {
        "os": platform.platform(),
        "python": sys.version.split()[0],
        "cpu_count": os.cpu_count(),
        "disk_free_gb": round(disk.free / (1024**3), 2),
        "gpu": detect_gpu(),
        "port_8000_in_use": check_port(8000),
        "port_5190_oip_listening": check_port(5190),
        "oip_token_env_set": bool(os.environ.get("TEAM07_OIP_TOKEN")),
        "project_files_ok": all((ROOT / p).exists() for p in [
            "backend/server.py", "frontend/index.html", "frontend/factory_renderer.js",
            "terminal/tui.py", "oip/plc/team07_factory.st", "data/raw/download_manifest.json"
        ]),
    }
    print(json.dumps(report, indent=2))
    return 0 if report["project_files_ok"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
