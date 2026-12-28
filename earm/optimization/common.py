import random
from ..schedule import decode_schedule

def random_candidate(task_ids, vm_count, rng):
    order = list(task_ids)
    rng.shuffle(order)
    return order, {t: rng.randrange(vm_count) for t in task_ids}

def score_candidate(workflow, vms, task_ids, fixed, candidate, deadline, base_assignment=None):
    order, assignment = candidate
    full_order = list(workflow.topological_order)
    # Preserve chromosome priority among repair tasks; append remaining tasks topologically.
    rank = {t: i for i, t in enumerate(order)}
    repair_set = set(task_ids)
    full_order.sort(key=lambda t: (0, rank[t]) if t in repair_set else (1, workflow.topological_order.index(t)))
    full_assignment = dict(base_assignment or {})
    full_assignment.update(assignment)
    full_assignment = {t: full_assignment.get(t, 0) for t in workflow.tasks}
    schedule = decode_schedule(workflow, vms, full_order, full_assignment, fixed=fixed)
    ms = schedule.makespan()
    return (ms, 0.0, max(0.0, ms-deadline)), schedule

def dominates(a, b):
    return all(x <= y for x, y in zip(a,b)) and any(x < y for x,y in zip(a,b))

def nondominated(items):
    result = []
    for item in items:
        if not any(dominates(other[0], item[0]) for other in items if other is not item):
            result.append(item)
    return result
