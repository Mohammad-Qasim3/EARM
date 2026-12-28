
from ..schedule import decode_schedule
from ..cloud import execution_time
from ..metrics import evaluate, objective_vector


# Weights for the schedule-instability objective.
ASSIGNMENT_CHANGE_WEIGHT = 1.0
START_TIME_SHIFT_WEIGHT = 1.0


def random_candidate(task_ids, vm_count, rng):

    order = list(task_ids)
    rng.shuffle(order)

    assignment = {
        tid: rng.randrange(vm_count)
        for tid in task_ids
    }

    return order, assignment


def score_candidate(
    workflow,
    vms,
    task_ids,
    fixed,
    candidate,
    deadline,
    base_assignment=None,
    failure_time=0.0,
    interrupted_ids=None,
    original_schedule=None
):
    """
    Evaluate a candidate using four minimization objectives.

    1. Workflow makespan
    2. Recovery overhead
    3. Schedule instability
    4. Deadline violation

    Schedule instability considers:
    - Changes in VM assignments of unaffected tasks.
    - Changes in start times of unaffected tasks.
    """

    order, assignment = candidate

    repair_set = set(task_ids)

    # Build a complete task ordering.
    full_order = list(workflow.topological_order)

    rank = {
        tid: index
        for index, tid in enumerate(order)
    }

    full_order.sort(
        key=lambda tid: (
            (0, rank[tid])
            if tid in repair_set
            else (
                1,
                workflow.topological_order.index(tid)
            )
        )
    )

    # Combine original assignments and candidate assignments.
    full_assignment = dict(base_assignment or {})
    full_assignment.update(assignment)

    full_assignment = {
        tid: full_assignment.get(tid, 0)
        for tid in workflow.tasks
    }

    # Decode the candidate schedule.
    schedule = decode_schedule(
        workflow,
        vms,
        full_order,
        full_assignment,
        fixed=fixed,
        not_before=failure_time
    )

    # -------------------------------------------------
    # Objective 1: Workflow makespan
    # -------------------------------------------------

    makespan = schedule.makespan()

    # -------------------------------------------------
    # Objective 2: Recovery overhead
    # -------------------------------------------------

    recovery_overhead = 0.0

    interrupted_ids = set(interrupted_ids or [])

    for tid in interrupted_ids:

        if original_schedule is not None:

            old_timing = original_schedule.timings.get(tid)

            if old_timing is not None:

                lost_time = max(
                    0.0,
                    failure_time - old_timing.start
                )

                recovery_overhead += lost_time

        new_timing = schedule.timings.get(tid)

        if new_timing is not None:

            task = workflow.tasks[tid]
            new_vm = next(
                vm for vm in vms
                if vm.vm_id == new_timing.vm_id
            )

            recovery_overhead += execution_time(
                task,
                new_vm
            )

    # -------------------------------------------------
    # Objective 3: Schedule instability
    # -------------------------------------------------

    fixed_ids = set(fixed)

    # Unaffected unfinished tasks.
    unaffected_ids = (
        set(workflow.tasks)
        - repair_set
        - fixed_ids
    )

    assignment_changes = 0
    normalized_start_time_shift = 0.0

    if original_schedule is not None:

        baseline_makespan = max(
            1.0,
            original_schedule.makespan()
        )

        for tid in unaffected_ids:

            old_timing = original_schedule.timings.get(tid)
            new_timing = schedule.timings.get(tid)

            if old_timing is None or new_timing is None:
                continue

            # VM assignment changes.
            if new_timing.vm_id != old_timing.vm_id:
                assignment_changes += 1

            # Normalized start-time changes.
            start_time_shift = abs(
                new_timing.start - old_timing.start
            )

            normalized_start_time_shift += (
                start_time_shift / baseline_makespan
            )

    else:

        # Fallback: assignment changes only.
        base_assignment = base_assignment or {}

        for tid in unaffected_ids:

            old_vm = base_assignment.get(tid)
            new_timing = schedule.timings.get(tid)

            if (
                old_vm is not None
                and new_timing is not None
                and new_timing.vm_id != old_vm
            ):
                assignment_changes += 1

    schedule_instability = (
        ASSIGNMENT_CHANGE_WEIGHT * assignment_changes
        +
        START_TIME_SHIFT_WEIGHT
        * normalized_start_time_shift
    )

    # -------------------------------------------------
    # Objective 4: Deadline violation
    # -------------------------------------------------

    values = evaluate(
        schedule,
        deadline,
        recovery_overhead,
        schedule_instability
    )

    return objective_vector(values), schedule


# -------------------------------------------------
# Pareto dominance
# -------------------------------------------------

def dominates(a, b):

    return (
        all(x <= y for x, y in zip(a, b))
        and any(x < y for x, y in zip(a, b))
    )


def nondominated(items):

    result = []

    for i, item in enumerate(items):

        is_dominated = any(
            dominates(other[0], item[0])
            for j, other in enumerate(items)
            if i != j
        )

        if not is_dominated:
            result.append(item)

    return result


# -------------------------------------------------
# Compromise solution selection
# -------------------------------------------------

def compromise_best(items):
    """
    Select a compromise solution using normalized
    Euclidean distance from the ideal objective vector.
    """

    if not items:
        raise ValueError(
            "Cannot select from an empty candidate set"
        )

    vectors = [item[0] for item in items]

    dimensions = len(vectors[0])

    minimum = [
        min(vector[i] for vector in vectors)
        for i in range(dimensions)
    ]

    maximum = [
        max(vector[i] for vector in vectors)
        for i in range(dimensions)
    ]

    def score(item):

        vector = item[0]
        total = 0.0

        for i in range(dimensions):

            scale = maximum[i] - minimum[i]

            if scale == 0:
                normalized = 0.0

            else:
                normalized = (
                    (vector[i] - minimum[i]) / scale
                )

            total += normalized ** 2

        return total

    return min(items, key=score)


# -------------------------------------------------
# Four-objective candidate ranking
# -------------------------------------------------

def _rank_by_normalized_objectives(evaluated):

    if not evaluated:
        return []

    vectors = [item[0] for item in evaluated]

    dimensions = len(vectors[0])

    minimum = [
        min(vector[i] for vector in vectors)
        for i in range(dimensions)
    ]

    maximum = [
        max(vector[i] for vector in vectors)
        for i in range(dimensions)
    ]

    def score(item):

        total = 0.0

        for i in range(dimensions):

            scale = maximum[i] - minimum[i]

            if scale == 0:
                normalized = 0.0

            else:
                normalized = (
                    (item[0][i] - minimum[i]) / scale
                )

            total += normalized ** 2

        return total

    return sorted(evaluated, key=score)


def rank_evaluated(evaluated):

    return _rank_by_normalized_objectives(evaluated)
