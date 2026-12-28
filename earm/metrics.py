from dataclasses import dataclass
from .models import Schedule

@dataclass
class ObjectiveValues:
    makespan: float
    recovery_overhead: float
    deadline_violation: float

def evaluate(schedule: Schedule, deadline: float, repair_runtime=0.0,
             migration_cost=0.0, restart_cost=0.0):
    ms = schedule.makespan()
    return ObjectiveValues(ms, repair_runtime + migration_cost + restart_cost,
                           max(0.0, ms - deadline))

def objective_vector(values):
    return (values.makespan, values.recovery_overhead, values.deadline_violation)
