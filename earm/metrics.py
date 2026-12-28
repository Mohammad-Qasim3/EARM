
from dataclasses import dataclass
from .models import Schedule


@dataclass
class ObjectiveValues:
    makespan: float
    recovery_overhead: float
    schedule_instability: float
    deadline_violation: float


def evaluate(
    schedule: Schedule,
    deadline: float,
    recovery_overhead: float = 0.0,
    schedule_instability: float = 0.0
):
    """
    Evaluate a candidate schedule using four minimization objectives.

    Recovery overhead is measured as lost execution plus the
    estimated re-execution time of interrupted tasks.
    """

    ms = schedule.makespan()

    deadline_violation = max(0.0, ms - deadline)

    return ObjectiveValues(
        makespan=ms,
        recovery_overhead=recovery_overhead,
        schedule_instability=schedule_instability,
        deadline_violation=deadline_violation
    )


def objective_vector(values: ObjectiveValues):
    return (
        values.makespan,
        values.recovery_overhead,
        values.schedule_instability,
        values.deadline_violation
    )
