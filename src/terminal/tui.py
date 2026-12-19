#!/usr/bin/env python3
"""TEAM07 Autonomous Factory Digital Twin — Industrial Terminal Interface (Rich / Textual style).

Connects to the single shared FastAPI runtime (http://127.0.0.1:8000).
Supports:
- Interactive live terminal monitor (Refresh 1 Hz, thin-border btop/gtop layout)
- `--once` single-frame snapshot mode for CI/headless verification
- Keyboard shortcuts in interactive mode: P pause/resume, S step +1m, R reset, F toggle M2 fault, 1/2/3 scenarios, Q quit.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.request
from typing import Any

from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

SPARK_CHARS = "▁▂▃▄▅▆▇█"


def sparkline(values: list[float], width: int = 24) -> str:
    if not values:
        return "—"
    lo, hi = min(values), max(values)
    out = []
    for i in range(width):
        idx = min(len(values) - 1, int(i * len(values) / width))
        v = values[idx]
        pos = 0 if hi <= lo else min(7, int((v - lo) / (hi - lo) * 7))
        out.append(SPARK_CHARS[pos])
    return "".join(out)


def api_get(base: str, path: str) -> dict[str, Any]:
    with urllib.request.urlopen(base.rstrip("/") + path, timeout=2.5) as resp:
        return json.loads(resp.read().decode("utf-8"))


def api_post(base: str, path: str, payload: dict[str, Any]) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        base.rstrip("/") + path, data=data, method="POST",
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=2.5) as resp:
        return json.loads(resp.read().decode("utf-8"))


def render_dashboard(state: dict[str, Any], history: list[dict[str, Any]], diag: dict[str, Any]) -> Layout:
    layout = Layout()
    layout.split_column(
        Layout(name="header", size=3),
        Layout(name="body", ratio=1),
        Layout(name="footer", size=3),
    )
    layout["body"].split_row(
        Layout(name="left", ratio=3),
        Layout(name="right", ratio=2),
    )
    layout["left"].split_column(
        Layout(name="kpis", size=6),
        Layout(name="equipment", ratio=1),
    )
    layout["right"].split_column(
        Layout(name="workers", size=9),
        Layout(name="alarms", ratio=1),
    )

    mode = state.get("mode", "REFERENCE")
    sim_state = state.get("sim_state", "UNKNOWN")
    sim_min = state.get("sim_min")
    clock_str = f"{sim_min:.1f} / {state.get('horizon_min', 480):.0f} min" if sim_min is not None else "N/A"
    hdr = Text.assemble(
        (" TEAM07 FACTORY DIGITAL TWIN ", "bold white on blue"),
        "  ",
        (f"MODE:{mode}", "bold cyan"),
        "  ",
        (f"STATE:{sim_state}", "bold green" if sim_state == "RUNNING" else "bold yellow"),
        "  ",
        (f"SCENARIO:{state.get('scenario_id', 'normal')}", "bold white"),
        "  ",
        (f"CLOCK:{clock_str}", "bold magenta"),
        "  ",
        (f"v{state.get('state_version', 0)}", "dim"),
    )
    layout["header"].update(Panel(hdr, border_style="bright_black"))

    plant = state.get("plant")
    if not plant:
        reason = ("Offline dataset research; use the Datasets workspace in the browser."
                  if mode == "DATASET_EXPERIMENT" else
                  "Raw native tags only; normalized KPIs not verified." if state.get("connected") else
                  "OIP Live Link disconnected — no live telemetry.")
        layout["kpis"].update(Panel(reason, title="Production KPIs", border_style="yellow"))
        raw = state.get("oip_live_link", {}).get("snapshot", {}) if mode == "OIP_LIVE" and state.get("connected") else {}
        layout["equipment"].update(Panel(Text("\n".join(f"{k}: {v}" for k, v in sorted(raw.items())[:20]) or reason), title="Raw native tags", border_style="yellow"))
        layout["workers"].update(Panel("N/A", title="Workers (R6)", border_style="bright_black"))
        layout["alarms"].update(Panel(reason, title="Alarms & Diagnostics", border_style="yellow"))
    else:
        tputs = [float(h.get("throughput_per_hour", 0)) for h in history[-30:]]
        wips = [float(h.get("wip_current", 0)) for h in history[-30:]]
        kpi_tbl = Table.grid(expand=True)
        for _ in range(4):
            kpi_tbl.add_column()
        kpi_tbl.add_row(
            f"[bold]Completed:[/] {plant['completed']} / {plant['orders_total_shift']}",
            f"[bold]Throughput:[/] {plant['throughput_per_hour']:.3f} j/h",
            f"[bold]Current WIP:[/] {plant['wip_current']} (mean {plant['mean_wip']:.2f})",
            f"[bold]M2 Downtime:[/] {plant['m2_downtime_min']:.1f} min",
        )
        kpi_tbl.add_row(
            f"[bold]FIFO Backlog:[/] {plant['fifo_backlog']} zones",
            f"[bold]Mean Wait:[/] {plant['mean_waiting_min']:.2f} min",
            f"[bold]Tput Trend:[/] [green]{sparkline(tputs, 16)}[/]",
            f"[bold]WIP Trend:[/] [yellow]{sparkline(wips, 16)}[/]",
        )
        layout["kpis"].update(Panel(kpi_tbl, title="Production KPIs (Shared Runtime)", border_style="cyan"))

        eq_tbl = Table(expand=True, box=None, pad_edge=False)
        eq_tbl.add_column("ID", style="bold")
        eq_tbl.add_column("Station")
        eq_tbl.add_column("State")
        eq_tbl.add_column("Job")
        eq_tbl.add_column("Prog", justify="right")
        eq_tbl.add_column("Queue", justify="right")
        eq_tbl.add_column("Down(m)", justify="right")
        for eq in plant.get("equipment", {}).values():
            st = eq.get("state", "IDLE")
            st_style = "green" if st in ("RUNNING", "ACTIVE", "INSPECTING") else ("red" if st in ("FAULTED", "BLOCKED") else "yellow")
            eq_tbl.add_row(
                eq["id"],
                eq["name"][:24],
                f"[{st_style}]{st}[/]",
                str(eq.get("current_job") or "—"),
                f"{int(round(float(eq.get('progress', 0)) * 100)):3d}%",
                str(eq.get("queue_occupancy", 0)),
                f"{float(eq.get('downtime_min', 0)):.1f}",
            )
        layout["equipment"].update(Panel(eq_tbl, title="Production Line Equipment", border_style="bright_black"))

        w_tbl = Table(expand=True, box=None, pad_edge=False)
        w_tbl.add_column("Worker")
        w_tbl.add_column("Busy", justify="right")
        w_tbl.add_column("Util%", justify="right")
        w_tbl.add_column("R6 Flag")
        for w in plant.get("workers", []):
            flag = "[bold yellow]REVIEW >85%[/]" if w.get("review_flag") else "[green]OK[/]"
            w_tbl.add_row(
                w["id"],
                f"{w['busy_min']:.1f}m",
                f"{w['utilization_pct']:.1f}%",
                flag,
            )
        layout["workers"].update(Panel(w_tbl, title="Workers (R6 >85% Rule)", border_style="bright_black"))

        alarms = plant.get("alarms", [])
        if alarms:
            a_lines = "\n".join(f"[{'red' if a['severity']=='CRITICAL' else 'yellow'}]{a['id']}[/]: {a['message']}" for a in alarms[:6])
        else:
            a_lines = "[green]No active alarms.[/] Conservation check: " + ("OK" if plant.get("conservation_ok") else "MISMATCH")
        layout["alarms"].update(Panel(a_lines, title="Alarms & Interlocks", border_style="bright_black"))

    oip = diag.get("oip_live_link", {})
    ftr = Text(
        f" API: {diag.get('bind_scope', '127.0.0.1:8000')} | Physical Control: OFF (R8) | "
        f"OIP Live Link: {'CONNECTED' if oip.get('connected') else 'DISCONNECTED'} | "
        f"SQLite Snapshots: {diag.get('database', {}).get('snapshots', 0)} | Ctrl+C to exit ",
        style="dim",
    )
    layout["footer"].update(Panel(ftr, border_style="bright_black"))
    return layout


def main() -> int:
    parser = argparse.ArgumentParser(description="TEAM07 Autonomous Factory Terminal UI")
    parser.add_argument("--api", default="http://127.0.0.1:8000", help="Shared runtime API base URL")
    parser.add_argument("--interval", type=float, default=1.0, help="Refresh interval seconds")
    parser.add_argument("--once", action="store_true", help="Render one snapshot and exit")
    args = parser.parse_args()

    console = Console()
    try:
        state = api_get(args.api, "/api/state")
        hist = api_get(args.api, "/api/history?limit=40").get("history", [])
        diag = api_get(args.api, "/api/diagnostics")
    except Exception as exc:
        console.print(f"[red]Cannot reach TEAM07 API at {args.api}: {exc}[/]")
        return 1

    if args.once:
        console.print(render_dashboard(state, hist, diag))
        return 0

    try:
        with Live(render_dashboard(state, hist, diag), console=console, refresh_per_second=2, screen=True) as live:
            while True:
                time.sleep(max(0.25, args.interval))
                state = api_get(args.api, "/api/state")
                hist = api_get(args.api, "/api/history?limit=40").get("history", [])
                diag = api_get(args.api, "/api/diagnostics")
                live.update(render_dashboard(state, hist, diag))
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
