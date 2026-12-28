from .models import Schedule, TaskTiming
from .cloud import execution_time

def decode_schedule(workflow, vms, order, assignment, fixed=None, completed=None):
    """Decode priority order + VM genes while enforcing DAG and single-VM capacity."""
    fixed = fixed or {}
    completed = completed or set()
    timings = dict(fixed)
    vm_ready = {v.vm_id: 0.0 for v in vms}
    for t in timings.values():
        vm_ready[t.vm_id] = max(vm_ready[t.vm_id], t.finish)

    scheduled = set(timings) | set(completed)
    pending = [i for i in order if i not in scheduled]
    # Repeatedly schedule only currently-ready tasks; preserve chromosome priority.
    while pending:
        progress = False
        for tid in list(pending):
            task = workflow.tasks[tid]
            if not set(task.parents).issubset(scheduled):
                continue
            vm_id = int(assignment.get(tid, 0)) % len(vms)
            vm = vms[vm_id]
            if not vm.available:
                alternatives = [x for x in vms if x.available]
                if not alternatives:
                    raise RuntimeError("No available VM")
                vm = min(alternatives, key=lambda x: vm_ready[x.vm_id] + execution_time(task, x))
                vm_id = vm.vm_id
            parent_finish = max((timings[p].finish for p in task.parents if p in timings), default=0.0)
            start = max(parent_finish, vm_ready[vm_id])
            finish = start + execution_time(task, vm)
            timings[tid] = TaskTiming(tid, vm_id, start, finish)
            vm_ready[vm_id] = finish
            scheduled.add(tid)
            pending.remove(tid)
            progress = True
        if not progress:
            raise ValueError("Could not decode schedule; check order and dependencies")
    return Schedule(timings)

def heft_schedule(workflow, vms):
    """Simple HEFT-inspired list scheduler using upward rank and earliest finish."""
    avg_speed = sum(v.mips for v in vms) / len(vms)
    rank = {}
    for tid in reversed(workflow.topological_order):
        task = workflow.tasks[tid]
        avg_exec = task.length / avg_speed
        rank[tid] = avg_exec + max((rank[c] for c in workflow.children[tid]), default=0.0)
    order = sorted(workflow.tasks, key=lambda x: rank[x], reverse=True)
    assignment, vm_ready, timings = {}, {v.vm_id: 0.0 for v in vms}, {}
    scheduled = set()
    for tid in order:
        task = workflow.tasks[tid]
        best = None
        for vm in vms:
            est = max([vm_ready[vm.vm_id]] + [timings[p].finish for p in task.parents])
            eft = est + execution_time(task, vm)
            if best is None or eft < best[0]:
                best = (eft, vm.vm_id, est)
        eft, vid, est = best
        timings[tid] = TaskTiming(tid, vid, est, eft)
        assignment[tid] = vid
        vm_ready[vid] = eft
        scheduled.add(tid)
    return Schedule(timings)
