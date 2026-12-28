import random
from .models import Disruption

def sample_failure(schedule, vms, time_fraction=0.35, seed=7):
    rng = random.Random(seed)
    candidates = [v for v in vms if any(t.vm_id == v.vm_id for t in schedule.timings.values())]
    vm = rng.choice(candidates)
    return Disruption(schedule.makespan() * time_fraction, vm.vm_id, "failure")
