'use strict';
const byId = id => document.getElementById(id);
const status = byId('status');
async function request(url, options) {
  const response = await fetch(url, options);
  if (!response.ok) throw new Error(`Request failed (${response.status})`);
  return response.json();
}
function tile(label, value, detail) {
  const box = document.createElement('div'); box.className = 'tile';
  const title = document.createElement('span'); title.textContent = label;
  const number = document.createElement('strong'); number.className = 'value'; number.textContent = value;
  box.append(title, number);
  if (detail) { const note = document.createElement('span'); note.textContent = detail; box.append(note); }
  return box;
}
const labels = {normal:'Normal demand', high_demand:'High demand', machine_fault:'Machine fault'};
async function init() {
  try {
    for (const s of await request('/scenarios')) {
      const option = document.createElement('option'); option.value = s.scenario_id; option.textContent = labels[s.scenario_id] || s.scenario_id; byId('scenario').append(option);
    }
    byId('scenario').disabled = false; byId('run').disabled = false; status.textContent = 'Ready. Seed is recorded; this model is deterministic.';
  } catch (error) { status.textContent = error.message; }
}
byId('controls').addEventListener('submit', async event => {
  event.preventDefault(); byId('run').disabled = true; status.textContent = 'Running simulation…';
  byId('exports').hidden = true; byId('events').replaceChildren(); byId('event-count').textContent = '';
  byId('metrics').replaceChildren(); byId('machines').replaceChildren();
  try {
    const run = await request('/runs', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({scenario_id:byId('scenario').value,seed:Number(byId('seed').value)})});
    const root = `/runs/${encodeURIComponent(run.run_id)}`;
    const [state, events, kpis] = await Promise.all([request(`${root}/state`),request(`${root}/events`),request(`${root}/kpis`)]);
    const s = kpis.summary; const fixed = v => v === null ? 'N/A' : v.toFixed(2);
    byId('metrics').replaceChildren(tile('Orders',s.orders),tile('Completed',s.completed),tile('Unfinished',s.unfinished),tile('Throughput',fixed(s.throughput_per_hour),'jobs/hour'),tile('Mean waiting',fixed(s.mean_wait_min),'minutes'),tile('Average WIP',fixed(s.mean_wip),'jobs'));
    byId('machines').replaceChildren(...state.machines.map(m=>tile(m.machine_id,m.status.toUpperCase(),`Queue: ${m.queue_size} · Downtime: ${m.downtime_min} min`)));
    const fragment = document.createDocumentFragment();
    for (const e of events) { const row=document.createElement('tr'); for(const value of [e.time_min,e.event_type,e.job_id,e.resource_id]) {const cell=document.createElement('td');cell.textContent=value??'—';row.append(cell);}fragment.append(row); }
    byId('events').replaceChildren(fragment); byId('event-count').textContent=`${events.length} events · version ${state.state_version}`;
    byId('csv').href=`${root}/export?format=csv`; byId('json').href=`${root}/export`; byId('exports').hidden=false;
    status.textContent=`Completed: ${labels[run.scenario.scenario_id]} · ${state.time_min} minutes · seed ${run.scenario.seed} · Run ${run.run_id}`;
  } catch(error) { status.textContent=error.message; }
  finally { byId('run').disabled=false; }
});
init();
