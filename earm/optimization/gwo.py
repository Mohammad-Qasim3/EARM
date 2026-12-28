import random
from .common import random_candidate, score_candidate, nondominated

def run_gwo(workflow, vms, task_ids, fixed, deadline, population=20, iterations=20, seed=7, base_assignment=None):
    rng = random.Random(seed)
    if not task_ids:
        from ..models import Schedule
        return Schedule(dict(fixed)), (0.0,0.0,0.0)
    wolves = [random_candidate(task_ids, len(vms), rng) for _ in range(population)]
    evaluated = []
    for it in range(iterations):
        evaluated = [(score_candidate(workflow,vms,task_ids,fixed,w,deadline,base_assignment)[0],
                      score_candidate(workflow,vms,task_ids,fixed,w,deadline,base_assignment)[1],w) for w in wolves]
        evaluated.sort(key=lambda z: (z[0][0], z[0][2]))
        leaders = [x[2] for x in evaluated[:3]]
        a = 2 - 2*it/max(1,iterations-1)
        next_wolves = []
        for w in wolves:
            order, assign = w
            new_order = order[:]
            new_assign = dict(assign)
            for t in task_ids:
                if rng.random() < 0.25*a:
                    leader = rng.choice(leaders)
                    new_assign[t] = leader[1][t]
            rng.shuffle(new_order) if rng.random() < 0.15*a else None
            next_wolves.append((new_order,new_assign))
        wolves = next_wolves
    evaluated = [(score_candidate(workflow,vms,task_ids,fixed,w,deadline,base_assignment)[0],
                  score_candidate(workflow,vms,task_ids,fixed,w,deadline,base_assignment)[1],w) for w in wolves]
    front = nondominated([(x[0],x[1]) for x in evaluated])
    best = min(front, key=lambda x: (x[0][0],x[0][2]))
    return best[1], best[0]
