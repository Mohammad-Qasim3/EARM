def reward_from_outcomes(old_makespan, new_makespan, repair_runtime,
                         deadline_violation, scale=1.0):
    improvement = (old_makespan-new_makespan)/max(old_makespan,1e-9)
    penalty = repair_runtime/max(old_makespan,1e-9)
    violation = 1.0 if deadline_violation > 0 else 0.0
    return scale*improvement - 0.25*penalty - 0.5*violation
