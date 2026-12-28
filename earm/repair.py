
from .models import ExecutionSnapshot, Schedule


def analyse_disruption(workflow, schedule, event):

    completed = {
        tid
        for tid, timing in schedule.timings.items()
        if timing.finish <= event.time
    }

    running_on_failed = {
        tid
        for tid, timing in schedule.timings.items()
        if (
            timing.vm_id == event.vm_id
            and timing.start <= event.time < timing.finish
        )
    }

    unfinished_on_failed = {
        tid
        for tid, timing in schedule.timings.items()
        if (
            timing.vm_id == event.vm_id
            and timing.finish > event.time
        )
    }

    affected = (
        unfinished_on_failed
        | workflow.descendants(unfinished_on_failed)
    )

    affected -= completed

    pending = set(workflow.tasks) - completed

    snapshot = ExecutionSnapshot(
        completed,
        running_on_failed,
        pending,
        event.time,
        {event.vm_id},
        {
            tid: schedule.timings[tid].finish
            for tid in completed
        }
    )

    return snapshot, affected


def fixed_snapshot_timings(workflow, schedule, snapshot):

    fixed = {}

    # Preserve completed tasks.
    for tid in snapshot.completed:
        fixed[tid] = schedule.timings[tid]

    # Preserve tasks already running on healthy VMs.
    for tid, timing in schedule.timings.items():

        if tid in snapshot.completed:
            continue

        if timing.vm_id in snapshot.failed_vms:
            continue

        if timing.start <= snapshot.now < timing.finish:
            fixed[tid] = timing

    return fixed


def build_repair_problem(
    workflow,
    schedule,
    snapshot,
    affected,
    vms,
    extended=False
):

    repair = set(affected)

    if extended:

        affected_vms = {
            schedule.timings[tid].vm_id
            for tid in affected
            if tid in schedule.timings
        }

        additional_tasks = {
            tid
            for tid, timing in schedule.timings.items()
            if (
                tid in snapshot.pending
                and timing.vm_id in affected_vms
            )
        }

        repair |= additional_tasks

    fixed = fixed_snapshot_timings(
        workflow,
        schedule,
        snapshot
    )

    # A fixed task must never be optimized again.
    repair -= set(fixed)

    return sorted(repair), fixed


def merge_repaired_schedule(
    workflow,
    old,
    repaired,
    completed,
    repair_ids
):

    merged = dict(repaired.timings)

    for tid, timing in old.timings.items():

        if tid not in repair_ids and tid not in completed:

            if tid not in merged:
                merged[tid] = timing

    return Schedule(merged)
