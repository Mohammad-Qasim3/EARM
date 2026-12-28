
import random

from .common import (
    random_candidate,
    score_candidate,
    nondominated,
    compromise_best,
    rank_evaluated
)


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
    original_schedule=None
):

    rng = random.Random(seed)

    population = max(4, int(population))
    iterations = max(1, int(iterations))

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

    wolves = [
        random_candidate(task_ids, len(vms), rng)
        for _ in range(population)
    ]

    evaluated = []

    for iteration in range(iterations):

        evaluated = [
            evaluate_candidate(wolf)
            for wolf in wolves
        ]

        ranked = rank_evaluated(evaluated)

        # Three best compromise solutions act as leaders.
        leaders = [
            item[2]
            for item in ranked[:3]
        ]

        a = (
            2.0
            - 2.0 * iteration / max(1, iterations - 1)
        )

        next_wolves = []

        for wolf in wolves:

            order, assignment = wolf

            new_order = order[:]
            new_assignment = dict(assignment)

            for tid in task_ids:

                if rng.random() < 0.25 * a:

                    leader = rng.choice(leaders)

                    new_assignment[tid] = (
                        leader[1][tid]
                    )

            if rng.random() < 0.15 * a:
                rng.shuffle(new_order)

            next_wolves.append(
                (new_order, new_assignment)
            )

        wolves = next_wolves

    # Evaluate the final population.
    evaluated = [
        evaluate_candidate(wolf)
        for wolf in wolves
    ]

    front = nondominated([
        (item[0], item[1])
        for item in evaluated
    ])

    best_values, best_schedule = compromise_best(front)

    return best_schedule, best_values
