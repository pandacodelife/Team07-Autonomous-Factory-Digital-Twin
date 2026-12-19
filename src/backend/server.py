"""FastAPI local-only server (127.0.0.1:8000) serving TEAM07 API, exports, and Web HMI."""
from __future__ import annotations

import csv
import io
import json
import os
import platform
import shutil
import sys
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import __version__
from .analytics import run_all_reference_scenarios, run_paired_policy_comparison, run_repeatability_check
from .config import API_HOST, API_PORT, FRONTEND_DIR, SCENARIOS
from .runtime import RuntimeManager


class CommandRequest(BaseModel):
    command_id: str | None = Field(default=None, max_length=64)
    target: str = Field(default="SIMULATION", max_length=32)
    action: str = Field(max_length=48)
    # Let the command gate reject and audit malformed values as well.
    expected_state_version: Any = None
    issued_at_epoch: Any = None
    params: dict[str, Any] = Field(default_factory=dict)


class OipConnectRequest(BaseModel):
    base_url: str | None = None
    token: str | None = None


def create_app(runtime: RuntimeManager | None = None) -> FastAPI:
    rt = runtime

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        nonlocal rt
        # Importing the module must not start a clock or lock the database.
        if rt is None:
            rt = RuntimeManager()
        _app.state.runtime = rt
        try:
            yield
        finally:
            rt.shutdown()
            if runtime is None:
                rt = None
                _app.state.runtime = None

    app = FastAPI(
        title="TEAM07 Autonomous Factory Digital Twin API",
        version=__version__,
        lifespan=lifespan,
    )
    app.state.runtime = rt

    # Localhost-only CORS (R8: no LAN/public exposure)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            f"http://127.0.0.1:{API_PORT}",
            f"http://localhost:{API_PORT}",
            "http://127.0.0.1:8000",
            "http://localhost:8000",
        ],
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "Authorization"],
    )

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        st = rt.get_state()
        return {
            "status": "ok",
            "version": __version__,
            "mode": st["mode"],
            "sim_state": st["sim_state"],
            "state_version": st["state_version"],
            "physical_control_enabled": False,
            "bind_host": API_HOST,
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        }

    @app.get("/api/state")
    def get_state() -> dict[str, Any]:
        return rt.get_state()

    @app.get("/api/kpi/report")
    def get_kpi_report() -> dict[str, Any]:
        state = rt.get_state()
        report = state.get("kpi_report")
        return {"run_id": state["run_id"], "mode": state["mode"],
                "source": state.get("kpi_report_source"), "available": report is not None,
                "report": report}

    @app.get("/api/scenarios")
    def list_scenarios() -> dict[str, Any]:
        return {"scenarios": SCENARIOS}

    @app.post("/api/commands")
    def post_command(req: CommandRequest) -> dict[str, Any]:
        return rt.execute_command(
            command_id=req.command_id,
            target=req.target,
            action=req.action,
            expected_state_version=req.expected_state_version,
            issued_at_epoch=req.issued_at_epoch,
            params=req.params,
        )

    @app.get("/api/commands/history")
    def command_history(limit: int = Query(50, ge=1, le=200)) -> dict[str, Any]:
        return {
            "chain": rt.validator.verify_chain(),
            "commands": rt.validator.history(limit=limit),
        }

    @app.get("/api/history")
    def history(limit: int = Query(120, ge=1, le=1000)) -> dict[str, Any]:
        return {"run_id": rt.run_id, "history": rt.db.get_history(rt.run_id, limit=limit)}

    @app.get("/api/events")
    def events(limit: int = Query(50, ge=1, le=500)) -> dict[str, Any]:
        return {"run_id": rt.run_id, "events": rt.db.get_events(rt.run_id, limit=limit)}

    @app.get("/api/analytics/reference")
    def analytics_reference(seed: int = Query(42)) -> dict[str, Any]:
        return run_all_reference_scenarios(seed=seed)

    @app.get("/api/analytics/repeatability")
    def analytics_repeatability(scenario_id: str = Query("normal"), seed: int = Query(42)) -> dict[str, Any]:
        if scenario_id not in SCENARIOS:
            raise HTTPException(status_code=400, detail=f"Unknown scenario '{scenario_id}'")
        return run_repeatability_check(scenario_id=scenario_id, seed=seed, runs=3)

    @app.get("/api/analytics/policy-comparison")
    def analytics_policy_comparison(seed_count: int = Query(10, ge=10, le=50)) -> dict[str, Any]:
        seeds = list(range(101, 101 + seed_count))
        return run_paired_policy_comparison(seeds=seeds)

    @app.get("/api/datasets")
    def get_datasets(refresh: bool = Query(False)) -> dict[str, Any]:
        return rt.get_datasets(refresh=refresh)

    @app.get("/api/oip/status")
    def oip_status() -> dict[str, Any]:
        return rt.live_link.status()

    @app.post("/api/oip/connect")
    def oip_connect(req: OipConnectRequest) -> dict[str, Any]:
        try:
            rt.live_link.configure(base_url=req.base_url, token=req.token)
            return rt.live_link.connect()
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @app.post("/api/oip/disconnect")
    def oip_disconnect() -> dict[str, Any]:
        rt.live_link.disconnect()
        return rt.live_link.status()

    @app.get("/api/diagnostics")
    def diagnostics() -> dict[str, Any]:
        disk = shutil.disk_usage(str(FRONTEND_DIR))
        return {
            "version": __version__,
            "platform": platform.platform(),
            "python_version": sys.version.split()[0],
            "cpu_count": os.cpu_count(),
            "disk_free_gb": round(disk.free / (1024**3), 2),
            "database": rt.db.stats(),
            "audit_chain": rt.validator.verify_chain(),
            "oip_live_link": rt.live_link.status(),
            "physical_control_paths": 0,
            "bind_scope": f"{API_HOST}:{API_PORT} (loopback only)",
        }

    @app.get("/api/export/report.json")
    def export_json() -> JSONResponse:
        payload = {
            "exported_utc": datetime.now(timezone.utc).isoformat(),
            "version": __version__,
            "current_state": rt.get_state(),
            "academic_verification": rt.get_academic_summary(),
            "datasets": rt.get_datasets(),
            "command_audit": rt.validator.history(limit=100),
            "events": rt.db.get_events(rt.run_id, limit=100),
        }
        return JSONResponse(
            content=payload,
            headers={"Content-Disposition": "attachment; filename=team07_evidence_report.json"},
        )

    @app.get("/api/export/report.csv")
    def export_csv() -> PlainTextResponse:
        ref = run_all_reference_scenarios(seed=rt.seed)["scenarios"]
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow([
            "mode", "seed", "scenario_id", "orders", "completed", "unfinished",
            "throughput_per_hour", "mean_waiting_min", "mean_wip",
            "m2_downtime_min", "m1_utilization_pct", "m2_utilization_pct",
            "matches_assignment2_reference",
        ])
        for sid, data in ref.items():
            k = data["kpis"]
            writer.writerow([
                "REFERENCE", rt.seed, sid, k["orders"], k["completed"], k["unfinished"],
                k["throughput_per_hour"], k["mean_waiting_min"], k["mean_wip"],
                k["m2_downtime_min"], k["m1_utilization_pct"], k["m2_utilization_pct"],
                data["all_reference_checks_pass"],
            ])
        return PlainTextResponse(
            content=buf.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=team07_scenarios_report.csv"},
        )

    # Serve Web HMI static files
    if FRONTEND_DIR.is_dir():
        @app.get("/")
        def serve_index() -> FileResponse:
            return FileResponse(str(FRONTEND_DIR / "index.html"))

        app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=API_HOST, port=API_PORT, log_level="info")
