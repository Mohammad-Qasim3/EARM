from .models import ExecutionSnapshot, TaskTiming, Schedule

def analyse_disruption(workflow, schedule, event):
    completed = {tid for tid, x in schedule.timings.items() if x.finish <= event.time}
    running_on_failed = {
        tid for tid, x in schedule.timings.items()
        if x.vm_id == event.vm_id and x.start < event.time < x.finish
    }
    unfinished_on_failed = {
        tid for tid, x in schedule.timings.items()
        if x.vm_id == event.vm_id and x.finish > event.time
    }
    affected = unfinished_on_failed | workflow.descendants(unfinished_on_failed)
    affected -= completed
    interrupted = running_on_failed
    pending = set(workflow.tasks) - completed
    return ExecutionSnapshot(completed, interrupted, pending, event.time,
                             {event.vm_id}, {t: event.time for t in completed}), affected

def fixed_completed_timings(schedule, completed):
    return {tid: schedule.timings[tid] for tid in completed}

def build_repair_problem(workflow, schedule, snapshot, affected, vms, extended=False):
    """Return repair task IDs and fixed completed timings. Unaffected pending tasks retain assignments."""
    repair = set(affected)
    if extended:
        # Extended neighbourhood: include unfinished tasks sharing VMs with affected tasks.
        affected_vms = {schedule.timings[t].vm_id for t in affected if t in schedule.timings}
        repair |= {tid for tid, x in schedule.timings.items()
                   if tid in snapshot.pending and x.vm_id in affected_vms}
    repair -= snapshot.completed
    fixed = fixed_completed_timings(schedule, snapshot.completed)
    return sorted(repair), fixed

def merge_repaired_schedule(workflow, old, repaired, completed, repair_ids):
    merged = dict(repaired.timings)
    for tid, timing in old.timings.items():
        if tid not in repair_ids and tid not in completed:
            # Keep unaffected assignments as a preference, but allow decoder to recompute timing.
            if tid not in merged:
                merged[tid] = timing
    return Schedule(merged)
