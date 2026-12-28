
import random

from .common import (
    random_candidate,
    score_candidate,
    nondominated,
    compromise_best,
    rank_evaluated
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
    original_schedule=None
):

    rng = random.Random(seed)

    population = max(4, int(population))
    generations = max(1, int(generations))

    def evaluate_candidate(candidate):

        values, schedule = score_candidate(
            workflow,
            vms,
            task_ids,
            fixed,
            candidate,
            deadline,
            base_assignment=base_assignment,
            failure_time=failure_time,
            interrupted_ids=interrupted_ids,
            original_schedule=original_schedule
        )

        return values, schedule, candidate

    # Initial population.
    pop = [
        random_candidate(task_ids, len(vms), rng)
        for _ in range(population)
    ]

    evaluated = [
        evaluate_candidate(candidate)
        for candidate in pop
    ]

    for generation in range(generations):

        ranked = rank_evaluated(evaluated)

        # Elitism.
        elite_count = max(2, population // 4)

        new_population = ranked[:elite_count]

        parent_pool = ranked[
            :max(2, population // 2)
        ]

        while len(new_population) < population:

            parent1, parent2 = rng.sample(
                parent_pool,
                2
            )

            order1 = parent1[2][0]
            order2 = parent2[2][0]

            cut = rng.randrange(len(task_ids) + 1)

            child_order = (
                order1[:cut]
                + [
                    tid for tid in order2
                    if tid not in order1[:cut]
                ]
            )

            child_assignment = dict(parent1[2][1])

            for tid in task_ids:

                if rng.random() < 0.5:
                    child_assignment[tid] = (
                        parent2[2][1][tid]
                    )

                if rng.random() < 0.1:
                    child_assignment[tid] = rng.randrange(
                        len(vms)
                    )

            child = (
                child_order,
                child_assignment
            )

            new_population.append(
                evaluate_candidate(child)
            )

        evaluated = new_population

    # Extract the final Pareto front.
    front = nondominated([
        (item[0], item[1])
        for item in evaluated
    ])

    # Select a balanced compromise solution.
    best_values, best_schedule = compromise_best(front)

    return best_schedule, best_values
