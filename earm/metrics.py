"""Objective definitions and evaluation for the EARM repair optimizer."""

from dataclasses import dataclass
import math

from .models import Schedule


@dataclass(frozen=True)
class ObjectiveValues:
    """Four minimization objectives returned in a fixed order."""

    makespan: float
    recovery_overhead: float
    schedule_instability: float
    deadline_violation: float


def evaluate(
    schedule: Schedule,
    deadline: float,
    recovery_overhead: float = 0.0,
    schedule_instability: float = 0.0,
) -> ObjectiveValues:
    """Evaluate a schedule using four minimization objectives.

    Args:
        schedule: Complete decoded workflow schedule.
        deadline: Workflow completion deadline.
        recovery_overhead: Lost execution plus re-execution overhead.
        schedule_instability: Assignment and start-time changes for
            unaffected unfinished tasks.

    Returns:
        ObjectiveValues ordered as makespan, recovery overhead,
        schedule instability, and deadline violation.
    """
    makespan = float(schedule.makespan())
    recovery_overhead = float(recovery_overhead)
    schedule_instability = float(schedule_instability)
    deadline = float(deadline)

    values = (makespan, recovery_overhead, schedule_instability, deadline)
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Objective inputs must be finite numbers.")

    return ObjectiveValues(
        makespan=max(0.0, makespan),
        recovery_overhead=max(0.0, recovery_overhead),
        schedule_instability=max(0.0, schedule_instability),
        deadline_violation=max(0.0, makespan - deadline),
    )


def objective_vector(values: ObjectiveValues) -> tuple[float, float, float, float]:
    """Return the four objectives in the framework's agreed order."""
    return (
        values.makespan,
        values.recovery_overhead,
        values.schedule_instability,
        values.deadline_violation,
    )

