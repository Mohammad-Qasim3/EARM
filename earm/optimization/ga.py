import random
from .common import random_candidate, score_candidate, nondominated

def run_ga(workflow, vms, task_ids, fixed, deadline, population=20, generations=20, seed=7, base_assignment=None):
    rng = random.Random(seed)
    if not task_ids:
        from ..models import Schedule
        return Schedule(dict(fixed)), (0.0, 0.0, 0.0)
    pop = [random_candidate(task_ids, len(vms), rng) for _ in range(population)]
    evaluated = [(*score_candidate(workflow,vms,task_ids,fixed,c,deadline,base_assignment), c) for c in pop]
    for _ in range(generations):
        evaluated.sort(key=lambda z: (z[0][0], z[0][2]))
        new = evaluated[:max(2, population//4)]
        while len(new) < population:
            p1, p2 = rng.sample(evaluated[:max(2,population//2)], 2)
            o1 = p1[2][0][:]
            cut = rng.randrange(len(task_ids)) if task_ids else 0
            child_order = o1[:cut] + [x for x in p2[2][0] if x not in o1[:cut]]
            child_assign = dict(p1[2][1])
            for t in task_ids:
                if rng.random() < 0.5: child_assign[t] = p2[2][1][t]
                if rng.random() < 0.1: child_assign[t] = rng.randrange(len(vms))
            c = (child_order, child_assign)
            vals, sch = score_candidate(workflow,vms,task_ids,fixed,c,deadline,base_assignment)
            new.append((vals,sch,c))
        evaluated = new[:population]
    front = nondominated([(x[0],x[1]) for x in evaluated])
    best = min(front, key=lambda x: (x[0][0],x[0][2]))
    return best[1], best[0]
