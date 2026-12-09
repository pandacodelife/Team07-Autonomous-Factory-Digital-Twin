"""Read-only reconstruction of virtual machine and queue state from saved events."""
from .workers import worker_usage


def snapshot(run, minute):
    horizon = run['scenario']['horizon_min']
    if type(minute) is not int or not 0 <= minute <= horizon:
        raise ValueError('minute must be within the simulated shift')
    machines = {name: {'machine_id': name, 'status': 'idle', 'job_id': None,
                       'queue_size': 0, 'busy_min': 0, 'downtime_min': 0}
                for name in ('M1', 'M2')}
    last = dict.fromkeys(machines, 0)
    version = 0
    arrived = completed = 0

    def accrue(name, time):
        m = machines[name]
        delta = time - last[name]
        if m['status'] == 'busy':
            m['busy_min'] += delta
        elif m['status'] == 'fault':
            m['downtime_min'] += delta
        last[name] = time

    for e in run['events']:
        t = e['time_min']
        if t > minute:
            break
        version = e['state_version']
        kind, name = e['event_type'], e['resource_id']
        if kind == 'job_arrived':
            arrived += 1
        elif kind == 'job_completed':
            completed += 1
        if name not in machines:
            continue
        accrue(name, t)
        m = machines[name]
        if kind == 'queue_entered':
            m['queue_size'] += 1
        elif kind == 'operation_started':
            m['queue_size'] -= 1
            m['status'], m['job_id'] = 'busy', e['job_id']
        elif kind == 'operation_finished':
            m['status'], m['job_id'] = 'idle', None
        elif kind in ('operation_paused', 'fault_started'):
            m['status'] = 'fault'
        elif kind == 'fault_ended':
            m['status'] = 'busy' if m['job_id'] else 'idle'
        elif kind == 'operation_resumed':
            m['status'] = 'busy'
    for name in machines:
        accrue(name, minute)
    return {'run_id': run['run_id'], 'time_min': minute, 'state_version': version,
            'machines': list(machines.values()),
            'workers': worker_usage(machines.values(), minute) if run['scenario'].get('dedicated_workers') else [],
            'arrived': arrived, 'completed': completed, 'wip': arrived - completed}
