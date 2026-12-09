'use strict';
const byId = id => document.getElementById(id);
const status = byId('status');
const labels = {normal:'Normal demand', high_demand:'High demand', machine_fault:'Machine fault'};
const fixed = v => v == null ? 'N/A' : v.toFixed(2);
let scenarios = [], activeRun = null, allEvents = [], replayRequest = 0, busy = false;
async function request(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(typeof body.detail === 'string' ? body.detail : `Request failed (${response.status})`);
  }
  return response.json();
}
function option(value, label) {
  const el = document.createElement('option'); el.value = value; el.textContent = label; return el;
}
function tile(label, value, detail) {
  const box = document.createElement('div'); box.className = 'tile';
  const title = document.createElement('span'); title.textContent = label;
  const number = document.createElement('strong'); number.className = 'value'; number.textContent = value;
  box.append(title, number);
  if (detail) { const note = document.createElement('span'); note.textContent = detail; box.append(note); }
  return box;
}
function configureJitter() {
  const scenario = scenarios.find(s => s.scenario_id === byId('scenario').value);
  if (scenario) {
    const max = scenario.arrival_interval_min - 1;
    byId('jitter').max = max;
    if (Number(byId('jitter').value) > max) byId('jitter').value = max;
  }
}
async function refreshHistory() {
  try {
    const runs = await request('/runs');
    byId('history').replaceChildren(option('', 'Select a saved run'), ...runs.map(r =>
      option(r.run_id, `${labels[r.scenario.scenario_id] || r.scenario.scenario_id} · ${r.summary.completed} jobs · ${r.run_id.slice(0, 8)}`)));
    byId('history').disabled = !runs.length;
    byId('history-status').textContent = `${runs.length} most recent saved runs`;
  } catch (error) { byId('history-status').textContent = error.message; }
}
function renderState(state) {
  byId('machines').replaceChildren(...state.machines.map(m => tile(m.machine_id, m.status.toUpperCase(),
    `Queue: ${m.queue_size} · Job: ${m.job_id || '—'} · Busy: ${m.busy_min} min · Downtime: ${m.downtime_min} min`)));
  byId('workers').replaceChildren(...(state.workers.length ? state.workers.map(w =>
    tile(w.worker_id, `${fixed(w.utilization_percent)}%`, `${w.machine_id} · ${w.busy_min}/${w.available_min} min · ${w.review_required ? 'REVIEW REQUIRED' : 'Within review threshold'}`)) :
    [tile('Dedicated operators', 'Disabled', 'Enable in run configuration to estimate workload.')]));
  byId('minute-label').textContent = `${state.time_min} min`;
  byId('replay-count').textContent = `Completed: ${state.completed} · WIP: ${state.wip} · Event version: ${state.state_version}`;
}
function renderEvents() {
  const filter = byId('event-filter').value;
  const events = filter ? allEvents.filter(e => e.event_type === filter) : allEvents;
  const fragment = document.createDocumentFragment();
  for (const e of events) {
    const row = document.createElement('tr');
    for (const value of [e.time_min,e.event_type,e.job_id,e.resource_id]) {
      const cell = document.createElement('td'); cell.textContent = value ?? '—'; row.append(cell);
    }
    fragment.append(row);
  }
  byId('events').replaceChildren(fragment);
  byId('event-count').textContent = `${events.length} of ${allEvents.length} events`;
}
async function showRun(run) {
  const root = `/runs/${encodeURIComponent(run.run_id)}`;
  const [state, events, kpis] = await Promise.all([request(`${root}/state?minute=${run.scenario.horizon_min}`), request(`${root}/events`), request(`${root}/kpis`)]);
  activeRun = run; allEvents = events;
  const s = kpis.summary;
  byId('metrics').replaceChildren(tile('Orders',s.orders),tile('Completed',s.completed),tile('Unfinished',s.unfinished),tile('Throughput',fixed(s.throughput_per_hour),'jobs/hour'),tile('Mean waiting',fixed(s.mean_wait_min),'minutes'),tile('Average WIP',fixed(s.mean_wip),'jobs'));
  byId('minute').max = run.scenario.horizon_min; byId('minute').value = run.scenario.horizon_min;
  renderState(state); byId('replay-controls').hidden = false;
  byId('event-filter').replaceChildren(option('', 'All events'), ...[...new Set(events.map(e => e.event_type))].sort().map(type => option(type, type)));
  byId('event-filter').disabled = false; renderEvents();
  byId('csv').href = `${root}/export?format=csv`; byId('summary-csv').href = `${root}/export?format=summary_csv`; byId('json').href = `${root}/export`;
  byId('exports').hidden = false;
  status.textContent = `Loaded: ${labels[run.scenario.scenario_id] || run.scenario.scenario_id} · seed ${run.scenario.seed} · Run ${run.run_id}`;
}
async function operate(action) {
  if (busy) return;
  busy = true; replayRequest++; byId('run').disabled = true; byId('load').disabled = true; byId('minute').disabled = true;
  status.textContent = 'Loading simulation…'; byId('replay-status').textContent = '';
  try { await showRun(await action()); }
  catch (error) { status.textContent = `Could not load run: ${error.message}`; }
  finally { busy = false; byId('run').disabled = false; byId('load').disabled = !byId('history').value; byId('minute').disabled = false; }
}
byId('controls').addEventListener('submit', async event => {
  event.preventDefault();
  if (!Number.isSafeInteger(Number(byId('seed').value))) { status.textContent = 'Seed must be a safe integer.'; return; }
  await operate(async () => {
    const run = await request('/runs', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({scenario_id:byId('scenario').value,seed:Number(byId('seed').value),arrival_jitter_min:Number(byId('jitter').value),dedicated_workers:byId('workers-enabled').checked})});
    await refreshHistory(); return run;
  });
});
byId('history').addEventListener('change', () => { byId('load').disabled = busy || !byId('history').value; });
byId('load').addEventListener('click', () => operate(() => request(`/runs/${encodeURIComponent(byId('history').value)}`)));
byId('scenario').addEventListener('change', configureJitter);
byId('event-filter').addEventListener('change', renderEvents);
byId('minute').addEventListener('input', async () => {
  if (!activeRun || busy) return;
  const ticket = ++replayRequest;
  try {
    const state = await request(`/runs/${encodeURIComponent(activeRun.run_id)}/state?minute=${byId('minute').value}`);
    if (ticket === replayRequest) { renderState(state); byId('replay-status').textContent = ''; }
  } catch (error) { if (ticket === replayRequest) byId('replay-status').textContent = error.message; }
});
async function init() {
  try {
    scenarios = await request('/scenarios');
    byId('scenario').replaceChildren(...scenarios.map(s => option(s.scenario_id, labels[s.scenario_id] || s.scenario_id)));
    configureJitter(); byId('scenario').disabled = false; byId('run').disabled = false;
    status.textContent = 'Ready. Choose a scenario or load a saved run.';
    await refreshHistory();
  } catch (error) { status.textContent = error.message; }
}
init();
