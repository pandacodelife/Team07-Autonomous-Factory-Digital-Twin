/* TEAM07 Autonomous Factory Digital Twin — Unified Web HMI Controller (v2.1) */
(() => {
  'use strict';

  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const fmt = (v, d = 2) => (v === null || v === undefined || Number.isNaN(Number(v))) ? 'N/A' : Number(v).toFixed(d);

  let state = null;
  let viewport = null;
  let selectedEq = 'M2';
  let forceSoftware = false;
  let pollBusy = false;
  let commandBusy = false;
  let commandRevision = 0;

  async function apiGet(path) {
    const r = await fetch(path, { cache: 'no-store' });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return r.json();
  }

  async function apiPost(path, body = {}) {
    const r = await fetch(path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return r.json();
  }

  async function sendCmd(action, target = 'SIMULATION', params = {}, overrideVersion = null) {
    if (commandBusy || !state) return;
    commandBusy = true;
    commandRevision += 1;
    const status = $('commandStatus');
    status.textContent = 'Command pending…';
    status.className = 'muted';
    renderState();
    try {
      const expected = overrideVersion !== null ? overrideVersion : state.state_version;
      const res = await apiPost('/api/commands', {
        target, action, expected_state_version: expected,
        issued_at_epoch: Date.now() / 1000, params,
      });
      if (res.state) state = res.state;
      status.textContent = res.executed ? `Applied: ${action}` : `Rejected: ${res.decision?.reason || 'command not applied'}`;
      status.className = 'badge ' + (res.executed ? 'ok' : 'err');
      refreshAudit();
      return res;
    } catch (error) {
      status.textContent = `Command outcome unavailable: ${error.message}. Refresh before retrying.`;
      status.className = 'badge err';
    } finally {
      commandBusy = false;
      commandRevision += 1;
      renderState();
    }
  }

  function badgeClass(s) {
    const u = String(s || '').toUpperCase();
    if (['RUNNING', 'ACTIVE', 'INSPECTING', 'OK', 'CLEAR', 'NORMAL', 'COMPLETED'].includes(u)) return 'ok';
    if (['FAULTED', 'BLOCKED', 'CRITICAL', 'STOPPED', 'DISCONNECTED'].includes(u)) return 'err';
    return 'warn';
  }

  function drawOpsTrend(history) {
    const c = $('opsTrendCanvas');
    if (!c) return;
    const ctx = c.getContext('2d');
    const w = c.width, h = c.height;
    ctx.fillStyle = '#10161d';
    ctx.fillRect(0, 0, w, h);

    const pad = { l: 44, r: 18, t: 14, b: 24 };
    const pw = w - pad.l - pad.r, ph = h - pad.t - pad.b;

    // Grid
    ctx.strokeStyle = '#222d38';
    ctx.lineWidth = 1;
    ctx.font = '11px Consolas, monospace';
    ctx.fillStyle = '#9eb0c2';
    const maxVal = Math.max(15, ...history.map((x) => Math.max(x.throughput_per_hour || 0, x.wip_current || 0, x.fifo_backlog || 0)));
    for (let i = 0; i <= 4; i++) {
      const y = pad.t + (ph * i) / 4;
      ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(pad.l + pw, y); ctx.stroke();
      ctx.fillText(((1 - i / 4) * maxVal).toFixed(0), 6, y + 4);
    }
    if (!history.length) {
      ctx.fillText('Collecting SQLite runtime snapshots...', pad.l + 16, pad.t + ph / 2);
      return;
    }

    const xOf = (i) => pad.l + (i / Math.max(1, history.length - 1)) * pw;
    const yOf = (v) => pad.t + ph - (Math.min(maxVal, Math.max(0, v)) / maxVal) * ph;

    const series = [
      ['throughput_per_hour', '#4ea1ff'],
      ['wip_current', '#d29922'],
      ['fifo_backlog', '#3fb950'],
    ];
    for (const [key, color] of series) {
      ctx.strokeStyle = color;
      ctx.lineWidth = 2;
      ctx.beginPath();
      history.forEach((p, idx) => {
        const x = xOf(idx), y = yOf(Number(p[key] || 0));
        idx ? ctx.lineTo(x, y) : ctx.moveTo(x, y);
      });
      ctx.stroke();
    }
    ctx.fillStyle = '#9eb0c2';
    ctx.fillText(`t=${fmt(history[0].sim_min, 1)}m`, pad.l, h - 6);
    ctx.fillText(`t=${fmt(history[history.length - 1].sim_min, 1)}m`, w - 80, h - 6);
  }

  function drawR3Chart(pairedRuns) {
    const c = $('r3ChartCanvas');
    if (!c || !pairedRuns?.length) return;
    const ctx = c.getContext('2d');
    const w = c.width, h = c.height;
    ctx.fillStyle = '#10161d';
    ctx.fillRect(0, 0, w, h);

    const pad = { l: 38, r: 16, t: 22, b: 26 };
    const pw = w - pad.l - pad.r, ph = h - pad.t - pad.b;
    const maxY = Math.max(85, ...pairedRuns.flatMap((r) => [r.fifo_completed, r.spt_pm_completed]));

    ctx.strokeStyle = '#222d38';
    ctx.font = '10px Consolas, monospace';
    ctx.fillStyle = '#9eb0c2';
    for (let i = 0; i <= 4; i++) {
      const y = pad.t + (ph * i) / 4;
      ctx.beginPath(); ctx.moveTo(pad.l, y); ctx.lineTo(pad.l + pw, y); ctx.stroke();
      ctx.fillText(String(Math.round((1 - i / 4) * maxY)), 6, y + 3);
    }

    const groupW = pw / pairedRuns.length;
    const barW = Math.max(8, groupW * 0.34);
    pairedRuns.forEach((r, i) => {
      const gx = pad.l + i * groupW + groupW * 0.14;
      const h1 = (r.fifo_completed / maxY) * ph;
      const h2 = (r.spt_pm_completed / maxY) * ph;
      ctx.fillStyle = '#d29922';
      ctx.fillRect(gx, pad.t + ph - h1, barW, h1);
      ctx.fillStyle = '#3fb950';
      ctx.fillRect(gx + barW + 3, pad.t + ph - h2, barW, h2);
      ctx.fillStyle = '#9eb0c2';
      ctx.fillText(`S${r.seed}`, gx + 2, h - 8);
    });

    // Legend
    ctx.fillStyle = '#d29922'; ctx.fillRect(pad.l, 6, 10, 8);
    ctx.fillStyle = '#e6edf3'; ctx.fillText('FIFO + Reactive (Completed)', pad.l + 15, 14);
    ctx.fillStyle = '#3fb950'; ctx.fillRect(pad.l + 205, 6, 10, 8);
    ctx.fillStyle = '#e6edf3'; ctx.fillText('SPT + Preventive Maint. (Completed)', pad.l + 220, 14);
  }

  function renderInspector() {
    const eq = state?.plant?.equipment?.[selectedEq];
    $('inspId').textContent = selectedEq;
    if (!eq) {
      $('inspectorTable').querySelector('tbody').innerHTML = '<tr><td colspan="2" class="muted">No normalized telemetry for selected station.</td></tr>';
      return;
    }
    const rows = [
      ['Station', eq.name],
      ['State', `<span class="badge ${badgeClass(eq.state)}">${esc(eq.state)}</span>`],
      ['Phase', esc(eq.phase || 'N/A')],
      ['Current Job', esc(eq.current_job || 'None')],
      ['Progress', `${Math.round((eq.progress || 0) * 100)}%`],
      ['Remaining (min)', fmt(eq.remaining_min, 2)],
      ['Queue Occupancy', String(eq.queue_occupancy ?? 'N/A')],
      ['Utilization (%)', eq.utilization_pct !== undefined ? `${fmt(eq.utilization_pct, 1)}%` : 'N/A'],
      ['Downtime (min)', fmt(eq.downtime_min, 2)],
      ['Sensor Present', eq.sensor_present ? 'TRUE' : 'FALSE'],
    ];
    $('inspectorTable').querySelector('tbody').innerHTML = rows
      .map(([k, v]) => `<tr><th>${esc(k)}</th><td class="num">${v}</td></tr>`)
      .join('');
  }

  function renderState() {
    if (!state) return;
    const modeEl = $('modeBadge');
    modeEl.textContent = `MODE: ${state.mode}`;
    modeEl.className = 'mode-pill ' + (state.mode === 'OIP_LIVE' ? (state.connected ? 'oip' : 'offline') : 'reference');

    const stEl = $('simStateBadge');
    stEl.textContent = state.sim_state;
    stEl.className = 'badge ' + badgeClass(state.sim_state);

    $('modeSelect').value = state.mode;
    $('scenarioSelect').value = state.scenario_id;
    $('speedSelect').value = String(state.speed);
    $('clockReadout').textContent = state.sim_min !== null
      ? `Sim ${fmt(state.sim_min, 1)} / ${fmt(state.horizon_min, 0)} min (v${state.state_version})`
      : `${state.mode === "DATASET_EXPERIMENT" ? "OFFLINE EXPERIMENT" : "CLOCK UNAVAILABLE"} (v${state.state_version})`;

    const plant = state.plant;
    const readOnly = state.mode !== 'REFERENCE' || commandBusy;
    $('modeSelect').disabled = commandBusy;
    for (const id of ['scenarioSelect','speedSelect','btnStart','btnPause','btnStep','btnReset','btnFault']) {
      $(id).disabled = readOnly;
    }
    if (viewport) viewport.setPlantState(plant);

    if (!plant) {
      $('kpiOrdersSub').textContent = 'No telemetry';
      $('kpiWipSub').textContent = 'Mean WIP: N/A';
      $('kpiCompleted').textContent = 'N/A';
      $('kpiThroughput').textContent = 'N/A';
      $('kpiWip').textContent = 'N/A';
      $('kpiBacklog').textContent = 'N/A';
      $('kpiWait').textContent = 'N/A';
      $('kpiDowntime').textContent = 'N/A';
      const reason = state.mode === 'DATASET_EXPERIMENT'
        ? 'Offline research — see the Datasets workspace.'
        : state.connected ? 'Raw native telemetry in Diagnostics; normalized production metrics unavailable.'
          : 'OIP Live Link disconnected. No live telemetry available.';
      $('equipList').textContent = reason;
      $('conservationBadge').textContent = 'CONSERVATION N/A';
      $('conservationBadge').className = 'badge';
      $('alarmCount').textContent = 'N/A';
      $('alarmCount').className = 'badge';
      $('alarmList').textContent = reason;
      $('workerTable').querySelector('tbody').innerHTML = '';
      $('workpieceTable').querySelector('tbody').innerHTML = '';
      $('recList').textContent = reason;
      renderInspector();
      return;
    }

    const report = state.kpi_report;
    const summary = report?.summary;
    const referenceMode = state.mode !== 'OIP_LIVE';
    $('kpiCompleted').textContent = String(summary?.completed ?? plant.completed ?? 'N/A');
    $('kpiOrdersSub').textContent = plant.orders_total_shift == null
      ? 'Shift order count unavailable'
      : `of ${plant.orders_total_shift} shift orders (${summary?.orders ?? plant.orders_released ?? 'N/A'} released)`;
    $('kpiThroughput').textContent = fmt(referenceMode ? summary?.throughput_per_hour : plant.throughput_per_hour, 3);
    $('kpiWip').textContent = String(plant.wip_current ?? 'N/A');
    $('kpiWipSub').textContent = `Mean WIP: ${fmt(referenceMode ? summary?.mean_wip : plant.mean_wip, 2)}`;
    $('kpiBacklog').textContent = String(plant.fifo_backlog ?? 'N/A');
    $('kpiWait').textContent = fmt(referenceMode ? summary?.mean_wait_min : plant.mean_waiting_min, 2);
    $('kpiDowntime').textContent = fmt(referenceMode ? (report ? report.machines.M2?.downtime_min ?? 0 : null) : plant.m2_downtime_min, 2);

    const cons = $('conservationBadge');
    cons.textContent = plant.conservation_ok ? 'CONSERVATION OK' : 'CONSERVATION MISMATCH';
    cons.className = 'badge ' + (plant.conservation_ok ? 'ok' : 'err');

    const m2Fault = state.manual_m2_fault === true;
    $('btnFault').textContent = m2Fault ? 'Clear M2 Fault' : 'Inject M2 Fault';

    const listHtml = Object.values(plant.equipment || {}).map((eq) => `
      <button type="button" class="equip-row ${eq.id === selectedEq ? 'selected' : ''}" data-eq="${esc(eq.id)}">
        <span><strong>${esc(eq.id)}</strong> <span class="muted">${esc(eq.name)}</span></span>
        <span class="badge ${badgeClass(eq.state)}">${esc(eq.state)}</span>
      </button>
    `).join('');
    $('equipList').innerHTML = listHtml;
    $('equipList').querySelectorAll('button').forEach((b) => {
      b.addEventListener('click', () => {
        selectedEq = b.dataset.eq;
        viewport?.selectEquipment(selectedEq);
        renderInspector();
        renderState();
      });
    });

    const alarms = plant.alarms || [];
    $('alarmCount').textContent = String(alarms.length);
    $('alarmCount').className = 'badge ' + (alarms.length ? 'err' : 'ok');
    $('alarmList').innerHTML = alarms.length
      ? alarms.map((a) => `<div class="alarm-item ${a.severity === 'CRITICAL' ? 'critical' : ''}"><strong>${esc(a.id)}</strong> (${esc(a.equipment_id)}) — ${esc(a.message)}</div>`).join('')
      : '<div class="muted">No active alarms.</div>';

    $('workerTable').querySelector('tbody').innerHTML = (plant.workers || []).map((w) => `
      <tr>
        <td>${esc(w.name)}</td>
        <td>${esc(w.station)}</td>
        <td class="num">${fmt(w.busy_min, 1)}</td>
        <td class="num">${fmt(w.available_min, 1)}</td>
        <td class="num">${fmt(w.utilization_pct, 1)}%</td>
        <td><span class="badge ${w.review_flag ? 'warn' : 'ok'}">${w.review_flag ? 'REVIEW (>85%)' : 'NORMAL'}</span></td>
      </tr>
    `).join('');

    $('recList').innerHTML = (state.recommendations || []).map((r) => `
      <div class="alarm-item ${r.priority === 'CRITICAL' ? 'critical' : ''}">
        <strong>${esc(r.title)}</strong><div class="muted">${esc(r.rationale)}</div>
      </div>
    `).join('') || '<div class="muted">No active operational advisories.</div>';

    $('workpieceTable').querySelector('tbody').innerHTML = (plant.workpieces || []).map((wp) => `
      <tr>
        <td class="mono">${esc(wp.job_id)}</td>
        <td>${esc(wp.stage)}</td>
        <td class="num">${wp.progress !== undefined ? `${Math.round(wp.progress * 100)}%` : `Slot ${wp.slot}`}</td>
      </tr>
    `).join('') || '<tr><td colspan="3" class="muted">No active workpieces on line.</td></tr>';

    renderInspector();
  }

  async function refreshState() {
    if (pollBusy || commandBusy) return;
    pollBusy = true;
    const revision = commandRevision;
    try {
      const next = await apiGet('/api/state');
      if (revision !== commandRevision) return;
      state = next;
      renderState();
      if (viewport) {
        const d = viewport.getDiagnostics();
        $('vpDiagLeft').textContent = `${d.backend} (${d.gpu_renderer}) · ${d.fps} FPS · ${d.frame_ms} ms · ${d.static_triangles + d.dynamic_triangles} tris`;
      }
    } catch (e) {
      if (revision !== commandRevision) return;
      $('simStateBadge').textContent = 'API OFFLINE';
      $('simStateBadge').className = 'badge err';
    } finally {
      pollBusy = false;
    }
  }

  async function refreshEventsAndHistory() {
    try {
      const [ev, hist] = await Promise.all([apiGet('/api/events?limit=25'), apiGet('/api/history?limit=120')]);
      if (ev.run_id !== state?.run_id || hist.run_id !== state?.run_id) return;
      $('eventTable').querySelector('tbody').innerHTML = (ev.events || []).map((e) => `
        <tr>
          <td class="num">${fmt(e.sim_min, 1)}</td>
          <td class="mono">${esc(e.event_type)}</td>
          <td>${esc(e.equipment_id || 'SYS')}</td>
          <td>${esc(e.message)}</td>
        </tr>
      `).join('');
      drawOpsTrend(hist.history || []);
    } catch (_) {}
  }

  async function refreshR1R2() {
    try {
      const [r1, r2] = await Promise.all([
        apiGet('/api/analytics/reference'),
        apiGet('/api/analytics/repeatability?scenario_id=normal&seed=42'),
      ]);
      $('r2Badge').textContent = r2.identical ? 'R2 PASS (3/3 IDENTICAL)' : 'R2 FAIL';
      $('r2Badge').className = 'badge ' + (r2.identical ? 'ok' : 'err');
      $('r1Table').querySelector('tbody').innerHTML = Object.values(r1.scenarios || {}).map((s) => {
        const k = s.kpis;
        return `
          <tr>
            <td><strong>${esc(s.scenario_name)}</strong></td>
            <td class="num">${k.orders}</td>
            <td class="num">${k.completed}</td>
            <td class="num">${k.unfinished}</td>
            <td class="num">${fmt(k.throughput_per_hour, 3)}</td>
            <td class="num">${fmt(k.mean_waiting_min, 2)}</td>
            <td class="num">${fmt(k.mean_wip, 2)}</td>
            <td class="num">${fmt(k.m2_downtime_min, 0)}</td>
            <td><span class="badge ${s.all_reference_checks_pass ? 'ok' : 'err'}">${s.all_reference_checks_pass ? 'EXACT MATCH' : 'DIFF'}</span></td>
          </tr>`;
      }).join('');
    } catch (_) {}
  }

  async function refreshR3() {
    try {
      const r3 = await apiGet('/api/analytics/policy-comparison?seed_count=10');
      const d = r3.paired_delta_spt_pm_minus_fifo;
      $('r3Summary').textContent = `Paired across ${r3.seed_count} shared seeds. Mean delta (SPT+PM minus FIFO): ${d.completed_mean_delta >= 0 ? '+' : ''}${d.completed_mean_delta} completed jobs, ${d.downtime_mean_delta_min} min M2 downtime, ${d.waiting_mean_delta_min} min mean wait.`;
      drawR3Chart(r3.paired_runs || []);
      $('r3Table').querySelector('tbody').innerHTML = Object.values(r3.policies || {}).map((p) => {
        const s = p.summary;
        return `
          <tr>
            <td><strong>${esc(p.label)}</strong></td>
            <td class="num">${fmt(s.completed_mean, 2)} ± ${fmt(s.completed_std, 2)}</td>
            <td class="num">${fmt(s.throughput_mean, 3)} ± ${fmt(s.throughput_std, 3)}</td>
            <td class="num">${fmt(s.waiting_mean_min, 2)} ± ${fmt(s.waiting_std_min, 2)}</td>
            <td class="num">${fmt(s.downtime_mean_min, 2)} ± ${fmt(s.downtime_std_min, 2)}</td>
          </tr>`;
      }).join('');
    } catch (_) {}
  }

  async function refreshAudit() {
    try {
      const data = await apiGet('/api/commands/history?limit=15');
      const ch = data.chain || {};
      $('auditChainBadge').textContent = ch.valid ? `CHAIN VERIFIED (${ch.checked})` : 'CHAIN INVALID';
      $('auditChainBadge').className = 'badge ' + (ch.valid ? 'ok' : 'err');
      $('cmdAuditTable').querySelector('tbody').innerHTML = (data.commands || []).map((c) => `
        <tr>
          <td class="mono">${esc(c.command_id)}</td>
          <td>${esc(c.target)}</td>
          <td class="mono">${esc(c.action)}</td>
          <td><span class="badge ${c.accepted ? 'ok' : 'err'}">${c.accepted ? 'ACCEPTED' : 'REJECTED'}</span></td>
          <td class="mono">${esc(c.reason_code)}</td>
        </tr>
      `).join('');
    } catch (_) {}
  }

  async function refreshDatasets(force = false) {
    try {
      const data = await apiGet('/api/datasets' + (force ? '?refresh=true' : ''));
      const ds = data.datasets || {};
      const cards = [];
      if (ds.ai4i_2020) {
        const a = ds.ai4i_2020, m = a.model_experiment || {}, cm = m.confusion_matrix || {};
        cards.push(`<div class="panel">
          <div class="panel-header"><h2>${esc(a.title)}</h2><span class="badge ok">${esc(a.license)}</span></div>
          <p class="muted">${esc(a.provenance)}</p>
          <table class="kv-table"><tbody>
            <tr><th>Rows / Failures</th><td class="num">${a.rows} / ${a.class_balance?.failures} (${a.class_balance?.failure_rate_pct}%)</td></tr>
            <tr><th>Model (80/20 Holdout)</th><td class="num">${esc(m.model)}</td></tr>
            <tr><th>Precision / Recall / F1 / PR-AUC</th><td class="num">${fmt(m.precision, 3)} / ${fmt(m.recall, 3)} / ${fmt(m.f1, 3)} / ${fmt(m.pr_auc, 3)}</td></tr>
            <tr><th>Confusion Matrix (TP/FP/TN/FN)</th><td class="num mono">${cm.tp} / ${cm.fp} / ${cm.tn} / ${cm.fn}</td></tr>
            <tr><th>SHA-256 (first 16)</th><td class="mono num">${esc((a.file_sha256 || '').slice(0, 16))}</td></tr>
          </tbody></table>
        </div>`);
      }
      if (ds.beverage_bottling) {
        const b = ds.beverage_bottling, sm = b.summary_metrics || {};
        cards.push(`<div class="panel">
          <div class="panel-header"><h2>${esc(b.title)}</h2><span class="badge ok">${esc(b.license)}</span></div>
          <p class="muted">${esc(b.provenance)}</p>
          <table class="kv-table"><tbody>
            <tr><th>Daily / Hourly Rows</th><td class="num">${b.daily_rows} / ${b.hourly_rows}</td></tr>
            <tr><th>Monitored / Operating / Down (h)</th><td class="num">${sm.total_monitored_hours} / ${sm.total_operating_hours} / ${sm.total_downtime_hours}</td></tr>
            <tr><th>Aggregate Efficiency / Downtime</th><td class="num">${sm.aggregate_efficiency_pct}% / ${sm.aggregate_downtime_fraction_pct}%</td></tr>
            <tr><th>Mean Daily Gallons/h (Total Bottles)</th><td class="num">${sm.mean_daily_gallons_per_hour} (${Number(sm.total_bottles_produced || 0).toLocaleString()})</td></tr>
          </tbody></table>
          <div class="prog-bar" style="margin-top:8px"><i style="width:${sm.aggregate_efficiency_pct || 0}%"></i></div>
          <div class="muted" style="font-size:11px;margin-top:4px">Operating time share: ${sm.aggregate_efficiency_pct}% vs Downtime share: ${sm.aggregate_downtime_fraction_pct}%</div>
        </div>`);
      }
      if (ds.workers_assembly) {
        const w = ds.workers_assembly;
        const rows = (w.workstation_summary || []).map((st) => `
          <tr>
            <td>${esc(st.workstation_id)} (${esc(st.type)})</td>
            <td class="num">${st.valid_cycles}</td>
            <td class="num">${st.mean_duration_min} min</td>
            <td class="num">${st.p90_duration_min} min</td>
            <td style="width:160px"><div class="prog-bar ${st.shift_240_task_review_flag ? 'warn' : ''}"><i style="width:${Math.min(100, st.shift_240_task_utilization_pct || 0)}%"></i></div></td>
            <td class="num"><span class="badge ${st.shift_240_task_review_flag ? 'warn' : 'ok'}">${st.shift_240_task_utilization_pct}%</span></td>
          </tr>
        `).join('');
        cards.push(`<div class="panel" style="grid-column:1/-1">
          <div class="panel-header"><h2>${esc(w.title)} (${w.total_valid_cycles} parsed cycles)</h2><span class="badge ok">${esc(w.license)}</span></div>
          <p class="muted">${esc(w.provenance)}</p>
          <table class="kv-table">
            <thead><tr><th>Workstation</th><th class="num">Valid Cycles</th><th class="num">Mean Cycle</th><th class="num">P90 Cycle</th><th>240-Task Load Bar</th><th class="num">R6 Util</th></tr></thead>
            <tbody>${rows}</tbody>
          </table>
        </div>`);
      }
      $('datasetsContainer').innerHTML = cards.join('');
    } catch (e) {
      $('datasetsContainer').innerHTML = `<div class="muted">Dataset load error: ${esc(e.message)}</div>`;
    }
  }

  async function refreshDiagnostics() {
    try {
      const d = await apiGet('/api/diagnostics');
      const o = d.oip_live_link || {};
      $('oipConnBadge').textContent = o.connected ? 'CONNECTED' : 'DISCONNECTED';
      $('oipConnBadge').className = 'badge ' + (o.connected ? 'ok' : 'err');
      $('oipTable').querySelector('tbody').innerHTML = [
        ['Endpoint', o.base_url],
        ['Connected (Fresh)', String(o.connected)],
        ['Program ID', o.program_id || 'N/A'],
        ['Source Hash', o.source_hash || 'N/A'],
        ['Discovered Variables', String(o.variable_count ?? 0)],
        ['Telemetry Age (s)', o.telemetry_age_sec ?? 'N/A'],
        ['Last Status / Error', o.last_error || 'OK'],
        ...Object.entries(o.snapshot || {}).map(([name, value]) => [`Raw tag: ${name}`, JSON.stringify(value)]),
      ].map(([k, v]) => `<tr><th>${esc(k)}</th><td class="num mono">${esc(v)}</td></tr>`).join('');

      const vd = viewport ? viewport.getDiagnostics() : {};
      $('diagTable').querySelector('tbody').innerHTML = [
        ['Release Version', d.version],
        ['Platform / Python', `${d.platform} · Python ${d.python_version}`],
        ['Bind Scope (R8)', d.bind_scope],
        ['Physical Control Paths', String(d.physical_control_paths)],
        ['SQLite Runs / Snapshots / Events', `${d.database?.runs} / ${d.database?.snapshots} / ${d.database?.events}`],
        ['3D Renderer Backend', `${vd.backend || 'N/A'} (${vd.gpu_renderer || 'N/A'})`],
        ['3D Frame Rate / Frame Time', `${vd.fps ?? 0} FPS / ${vd.frame_ms ?? 0} ms`],
        ['Audit Chain Valid', `${d.audit_chain?.valid} (${d.audit_chain?.checked} cmds)`],
      ].map(([k, v]) => `<tr><th>${esc(k)}</th><td class="num mono">${esc(v)}</td></tr>`).join('');
    } catch (_) {}
  }

  document.querySelectorAll('.nav-tab').forEach((tab) => {
    tab.addEventListener('click', () => {
      document.querySelectorAll('.nav-tab').forEach((t) => { t.classList.remove('active'); t.setAttribute('aria-selected', 'false'); });
      document.querySelectorAll('.workspace').forEach((w) => w.classList.remove('active'));
      tab.classList.add('active');
      tab.setAttribute('aria-selected', 'true');
      $(tab.dataset.ws).classList.add('active');
      if (tab.dataset.ws === 'ws-analytics') { refreshR1R2(); refreshR3(); refreshAudit(); }
      if (tab.dataset.ws === 'ws-datasets') refreshDatasets(false);
      if (tab.dataset.ws === 'ws-diagnostics') refreshDiagnostics();
      if (tab.dataset.ws === 'ws-operations') refreshEventsAndHistory();
    });
  });

  $('btnStart').addEventListener('click', () => sendCmd('start'));
  $('btnPause').addEventListener('click', () => sendCmd('pause'));
  $('btnStep').addEventListener('click', () => sendCmd('step', 'SIMULATION', { minutes: 1.0 }));
  $('btnReset').addEventListener('click', () => sendCmd('reset'));
  $('speedSelect').addEventListener('change', (e) => sendCmd('set_speed', 'SIMULATION', { speed: Number(e.target.value) }));
  $('scenarioSelect').addEventListener('change', (e) => sendCmd('set_scenario', 'SIMULATION', { scenario_id: e.target.value }));
  $('modeSelect').addEventListener('change', (e) => sendCmd('set_mode', 'SIMULATION', { mode: e.target.value }));
  $('btnFault').addEventListener('click', () => {
    const isFaulted = state?.manual_m2_fault === true;
    sendCmd(isFaulted ? 'clear_fault' : 'inject_fault', 'M2');
  });

  document.querySelectorAll('[data-cam]').forEach((b) => b.addEventListener('click', () => viewport?.setPreset(b.dataset.cam)));
  $('btnFocus').addEventListener('click', () => viewport?.focusSelected());
  $('btnToggleGrid').addEventListener('click', () => {
    if (!viewport) return;
    viewport.showGrid = !viewport.showGrid;
    viewport.rebuildStatic();
    $('btnToggleGrid').textContent = `Grid: ${viewport.showGrid ? 'ON' : 'OFF'}`;
  });
  $('btnToggleLabels').addEventListener('click', () => {
    if (!viewport) return;
    viewport.showLabels = !viewport.showLabels;
    $('btnToggleLabels').textContent = `Labels: ${viewport.showLabels ? 'ON' : 'OFF'}`;
  });
  $('btnToggleSensors').addEventListener('click', () => {
    if (!viewport) return;
    viewport.showSensors = !viewport.showSensors;
    $('btnToggleSensors').textContent = `Sensors: ${viewport.showSensors ? 'ON' : 'OFF'}`;
  });
  $('btnToggleLighting').addEventListener('click', () => {
    if (!viewport) return;
    viewport.nightMode = !viewport.nightMode;
    $('btnToggleLighting').textContent = `Shift: ${viewport.nightMode ? 'Night' : 'Day'}`;
  });
  $('qualitySelect').addEventListener('change', (e) => viewport?.setQuality(e.target.value));
  $('btnForceSoftware').addEventListener('click', () => {
    if (!viewport) return;
    forceSoftware = !forceSoftware;
    viewport.initBackend(forceSoftware);
    $('btnForceSoftware').textContent = forceSoftware ? 'Renderer: Software 2D' : 'Renderer: Auto';
  });
  $('btnMaximize').addEventListener('click', () => {
    const g = $('factoryGrid');
    const max = g.classList.toggle('maximized');
    $('btnMaximize').textContent = max ? 'Show Inspector' : 'Maximize';
  });
  $('btnFullscreen').addEventListener('click', () => {
    const stage = $('vpStage');
    if (document.fullscreenElement) document.exitFullscreen?.();
    else stage.requestFullscreen?.();
  });

  $('btnRunR1').addEventListener('click', refreshR1R2);
  $('btnRunR3').addEventListener('click', refreshR3);
  $('btnTestStale').addEventListener('click', () => sendCmd('start', 'SIMULATION', {}, 0));
  $('btnTestPhysical').addEventListener('click', () => sendCmd('plc_force_output', 'M2', { physical_actuation: true }));
  $('btnRefreshDatasets').addEventListener('click', () => refreshDatasets(true));
  $('btnOipConnect').addEventListener('click', async () => {
    try {
      await apiPost('/api/oip/connect', { base_url: $('oipUrl').value, token: $('oipToken').value });
      $('oipToken').value = '';
      await refreshDiagnostics();
      await refreshState();
    } catch (e) { alert('OIP Connect error: ' + e.message); }
  });
  $('btnOipDisconnect').addEventListener('click', async () => {
    await apiPost('/api/oip/disconnect');
    await refreshDiagnostics();
    await refreshState();
  });

  viewport = new window.Team07Viewport($('vpStage'), {
    onSelect: (id) => { selectedEq = id; renderInspector(); renderState(); },
  });
  window.__team07Viewport = viewport;

  refreshState();
  refreshEventsAndHistory();
  setInterval(() => { if (!document.hidden) refreshState(); }, 500);
  setInterval(() => { if (!document.hidden) refreshEventsAndHistory(); }, 2000);
})();
