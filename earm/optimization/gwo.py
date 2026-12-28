"""Discrete Grey Wolf Optimizer-inspired EARM schedule repair."""

import random

from .common import (
    score_candidate,
    nondominated,
    compromise_best,
    rank_evaluated,
)


def _make_candidate(task_ids, vm_ids, rng):
    order = list(task_ids)
    rng.shuffle(order)
    assignment = {task_id: rng.choice(vm_ids) for task_id in task_ids}
    return order, assignment


def _evaluate_population(
    workflow,
    vms,
    task_ids,
    fixed,
    wolves,
    deadline,
    base_assignment,
    failure_time,
    interrupted_ids,
    original_schedule,
):
    evaluated = []
    for wolf in wolves:
        values, schedule = score_candidate(
            workflow=workflow,
            vms=vms,
            task_ids=task_ids,
            fixed=fixed,
            candidate=wolf,
            deadline=deadline,
            base_assignment=base_assignment,
            failure_time=failure_time,
            interrupted_ids=interrupted_ids,
            original_schedule=original_schedule,
        )
        evaluated.append((values, schedule, wolf))
    return evaluated


def run_gwo(
    workflow,
    vms,
    task_ids,
    fixed,
    deadline,
    population=20,
    iterations=20,
    seed=7,
    base_assignment=None,
    failure_time=0.0,
    interrupted_ids=None,
    original_schedule=None,
):
    """Run a discrete GWO-inspired search.

    Returns (selected_schedule, four_objective_tuple). Candidate evaluation
    is performed once per wolf per iteration.
    """
    if not vms:
        raise ValueError("GWO requires at least one VM.")
    if population < 3:
        raise ValueError("GWO population must be at least 3.")
    if iterations < 1:
        raise ValueError("GWO iterations must be at least 1.")

    rng = random.Random(seed)
    vm_ids = [vm.vm_id for vm in vms]
    task_ids = list(task_ids)
    interrupted_ids = set(interrupted_ids or [])

    if not task_ids:
        values, schedule = score_candidate(
            workflow=workflow,
            vms=vms,
            task_ids=task_ids,
            fixed=fixed,
            candidate=([], {}),
            deadline=deadline,
            base_assignment=base_assignment,
            failure_time=failure_time,
            interrupted_ids=interrupted_ids,
            original_schedule=original_schedule,
        )
        return schedule, values

    wolves = [
        _make_candidate(task_ids, vm_ids, rng)
        for _ in range(population)
    ]

    for iteration in range(iterations):
        evaluated = _evaluate_population(
            workflow, vms, task_ids, fixed, wolves, deadline,
            base_assignment, failure_time, interrupted_ids, original_schedule
        )
        ranked = rank_evaluated(evaluated)
        leaders = [item[2] for item in ranked[:3]]

        # Linearly decrease the exploration coefficient.
        a = 2.0 - 2.0 * iteration / max(1, iterations - 1)
        next_wolves = []

        for wolf in wolves:
            order, assignment = wolf
            new_order = list(order)
            new_assignment = dict(assignment)

            for task_id in task_ids:
                if rng.random() < 0.25 * a:
                    leader = rng.choice(leaders)
                    new_assignment[task_id] = leader[1][task_id]

            if rng.random() < 0.15 * a:
                rng.shuffle(new_order)

            next_wolves.append((new_order, new_assignment))

        wolves = next_wolves

    evaluated = _evaluate_population(
        workflow, vms, task_ids, fixed, wolves, deadline,
        base_assignment, failure_time, interrupted_ids, original_schedule
    )
    front = nondominated([(item[0], item[1]) for item in evaluated])
    best_values, best_schedule = compromise_best(front)
    return best_schedule, best_values

