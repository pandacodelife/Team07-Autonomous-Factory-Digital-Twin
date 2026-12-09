"""Dedicated-operator reference assumption; no shared labor contention."""


def worker_usage(machines, available_min):
    workers = []
    for index, machine in enumerate(machines, 1):
        busy = machine['busy_min']
        percent = 100 * busy / available_min if available_min else 0
        workers.append({'worker_id': f'W{index}', 'machine_id': machine['machine_id'],
                        'busy_min': busy, 'available_min': available_min,
                        'utilization_percent': percent,
                        'review_required': busy * 100 > available_min * 85})
    return workers
