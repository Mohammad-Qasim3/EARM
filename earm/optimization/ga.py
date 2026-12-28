"""Genetic Algorithm for selective EARM schedule repair."""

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


def _evaluate_candidate(
    workflow,
    vms,
    task_ids,
    fixed,
    candidate,
    deadline,
    base_assignment,
    failure_time,
    interrupted_ids,
    original_schedule,
):
    return score_candidate(
        workflow=workflow,
        vms=vms,
        task_ids=task_ids,
        fixed=fixed,
        candidate=candidate,
        deadline=deadline,
        base_assignment=base_assignment,
        failure_time=failure_time,
        interrupted_ids=interrupted_ids,
        original_schedule=original_schedule,
    )


def run_ga(
    workflow,
    vms,
    task_ids,
    fixed,
    deadline,
    population=20,
    generations=20,
    seed=7,
    base_assignment=None,
    failure_time=0.0,
    interrupted_ids=None,
    original_schedule=None,
):
    """Run GA and return (selected_schedule, four_objective_tuple).

    The additional failure arguments are passed to the common candidate
    evaluator so recovery overhead and schedule instability are calculated
    consistently with GWO.
    """
    if not vms:
        raise ValueError("GA requires at least one VM.")
    if population < 2:
        raise ValueError("GA population must be at least 2.")
    if generations < 0:
        raise ValueError("GA generations cannot be negative.")

    rng = random.Random(seed)
    vm_ids = [vm.vm_id for vm in vms]
    task_ids = list(task_ids)
    interrupted_ids = set(interrupted_ids or [])

    # Even with no explicitly affected tasks, decode the remaining workflow
    # using the original assignments and evaluate the resulting schedule.
    if not task_ids:
        candidate = ([], {})
        values, schedule = _evaluate_candidate(
            workflow, vms, task_ids, fixed, candidate, deadline,
            base_assignment, failure_time, interrupted_ids, original_schedule
        )
        return schedule, values

    population_candidates = [
        _make_candidate(task_ids, vm_ids, rng)
        for _ in range(population)
    ]

    evaluated = []
    for candidate in population_candidates:
        values, schedule = _evaluate_candidate(
            workflow, vms, task_ids, fixed, candidate, deadline,
            base_assignment, failure_time, interrupted_ids, original_schedule
        )
        evaluated.append((values, schedule, candidate))

    for _ in range(generations):
        ranked = rank_evaluated(evaluated)
        elite_count = min(population, max(2, population // 4))
        new_population = ranked[:elite_count]

        parent_pool = ranked[:max(2, population // 2)]

        while len(new_population) < population:
            parent1, parent2 = rng.sample(parent_pool, 2)
            order1, assignment1 = parent1[2]
            order2, assignment2 = parent2[2]

            cut = rng.randrange(len(task_ids))
            prefix = order1[:cut]
            child_order = prefix + [
                task_id for task_id in order2 if task_id not in prefix
            ]

            child_assignment = dict(assignment1)
            for task_id in task_ids:
                if rng.random() < 0.5:
                    child_assignment[task_id] = assignment2[task_id]
                if rng.random() < 0.1:
                    child_assignment[task_id] = rng.choice(vm_ids)

            child = (child_order, child_assignment)
            values, schedule = _evaluate_candidate(
                workflow, vms, task_ids, fixed, child, deadline,
                base_assignment, failure_time, interrupted_ids, original_schedule
            )
            new_population.append((values, schedule, child))

        evaluated = new_population[:population]

    front = nondominated([(item[0], item[1]) for item in evaluated])
    best_values, best_schedule = compromise_best(front)
    return best_schedule, best_values

