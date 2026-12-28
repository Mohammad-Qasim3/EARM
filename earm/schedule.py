from .models import Schedule, TaskTiming
from .cloud import execution_time


def _earliest_available_start(vm_id, earliest_start, duration, timings):
    """
    Find the earliest start time on a VM that does not overlap
    with any task already present in timings.
    """
    intervals = sorted(
        (timing.start, timing.finish)
        for timing in timings.values()
        if timing.vm_id == vm_id
    )

    start = float(earliest_start)

    for interval_start, interval_finish in intervals:
        if start + duration <= interval_start:
            break

        if start < interval_finish:
            start = interval_finish

    return start


def decode_schedule(
    workflow,
    vms,
    order,
    assignment,
    fixed=None,
    completed=None,
    not_before=0.0
):
    """
    Decode task priorities and VM assignments into a feasible schedule.

    Fixed tasks retain their original timings. Newly scheduled tasks
    respect the recovery-time lower bound, parent completion times,
    and VM non-overlap constraints.

    The decoder searches for the earliest feasible idle gap on each VM
    instead of always scheduling after the latest fixed task.
    """
    fixed = fixed or {}
    completed = completed or set()

    # Preserve the original timings of fixed tasks.
    timings = dict(fixed)

    vm_by_id = {vm.vm_id: vm for vm in vms}

    if not vm_by_id:
        raise ValueError("At least one VM is required to decode a schedule.")

    scheduled = set(timings) | set(completed)

    pending = [
        tid for tid in order
        if tid not in scheduled
    ]

    while pending:
        progress = False

        for tid in list(pending):
            task = workflow.tasks[tid]

            # Wait until every parent has been scheduled or completed.
            if not set(task.parents).issubset(scheduled):
                continue

            requested_vm = assignment.get(tid, 0)

            # Prefer an exact VM-ID match. Retain compatibility with
            # assignment vectors that use VM-list positions.
            if requested_vm in vm_by_id:
                vm = vm_by_id[requested_vm]
            elif (
                isinstance(requested_vm, int)
                and 0 <= requested_vm < len(vms)
            ):
                vm = vms[requested_vm]
            else:
                raise ValueError(
                    f"Task {tid} has an invalid VM assignment: "
                    f"{requested_vm}"
                )

            parent_finish = max(
                (
                    timings[parent_id].finish
                    for parent_id in task.parents
                    if parent_id in timings
                ),
                default=0.0
            )

            earliest_start = max(
                float(not_before),
                parent_finish
            )

            # If the selected VM has failed, choose the available VM
            # that gives this task the earliest feasible finish.
            if not vm.available:
                alternatives = [
                    candidate_vm
                    for candidate_vm in vms
                    if candidate_vm.available
                ]

                if not alternatives:
                    raise RuntimeError(
                        "No available VM for task execution."
                    )

                best = None

                for candidate_vm in alternatives:
                    duration = execution_time(task, candidate_vm)

                    candidate_start = _earliest_available_start(
                        candidate_vm.vm_id,
                        earliest_start,
                        duration,
                        timings
                    )

                    candidate_finish = candidate_start + duration

                    if best is None or candidate_finish < best[0]:
                        best = (
                            candidate_finish,
                            candidate_vm,
                            candidate_start
                        )

                finish, vm, start = best
                vm_id = vm.vm_id

            else:
                vm_id = vm.vm_id
                duration = execution_time(task, vm)

                start = _earliest_available_start(
                    vm_id,
                    earliest_start,
                    duration,
                    timings
                )

                finish = start + duration

            timings[tid] = TaskTiming(
                tid,
                vm_id,
                start,
                finish
            )

            scheduled.add(tid)
            pending.remove(tid)
            progress = True

        if not progress:
            raise ValueError(
                "Could not decode schedule; check task order, "
                "workflow dependencies, fixed timings, and completed tasks."
            )

    return Schedule(timings)


def heft_schedule(workflow, vms):
    """
    Simple HEFT-inspired initial list scheduler.
    """

    avg_speed = sum(v.mips for v in vms) / len(vms)

    rank = {}

    for tid in reversed(workflow.topological_order):

        task = workflow.tasks[tid]

        avg_exec = task.length / avg_speed

        rank[tid] = (
            avg_exec
            + max(
                (
                    rank[c]
                    for c in workflow.children[tid]
                ),
                default=0.0
            )
        )

    order = sorted(
        workflow.tasks,
        key=lambda x: rank[x],
        reverse=True
    )

    assignment = {}

    vm_ready = {
        v.vm_id: 0.0
        for v in vms
    }

    timings = {}

    for tid in order:

        task = workflow.tasks[tid]

        best = None

        for vm in vms:

            est = max(
                [vm_ready[vm.vm_id]]
                + [
                    timings[p].finish
                    for p in task.parents
                ]
            )

            eft = est + execution_time(task, vm)

            if best is None or eft < best[0]:
                best = (eft, vm.vm_id, est)

        eft, vid, est = best

        timings[tid] = TaskTiming(
            tid,
            vid,
            est,
            eft
        )

        assignment[tid] = vid

        vm_ready[vid] = eft

    return Schedule(timings)
