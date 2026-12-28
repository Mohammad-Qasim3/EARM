from .schedule import heft_schedule
from .events import sample_failure
from .repair import analyse_disruption, build_repair_problem
from .optimization.ga import run_ga
from .optimization.gwo import run_gwo

class EARMPrototype:
    def __init__(self, workflow, vms, deadline, seed=7):
        self.workflow, self.vms, self.deadline, self.seed = workflow, vms, deadline, seed

    def run_once(self, method="ga", extended=False, disruption_fraction=0.35):
        initial = heft_schedule(self.workflow, self.vms)
        event = sample_failure(initial, self.vms, disruption_fraction, self.seed)
        snapshot, affected = analyse_disruption(self.workflow, initial, event)
        repair_ids, fixed = build_repair_problem(
            self.workflow, initial, snapshot, affected, self.vms, extended
        )
        # Failed VM is unavailable during repair.
        old_availability = {v.vm_id:v.available for v in self.vms}
        self.vms[event.vm_id].available = False
        if method == "ga":
            repaired, objectives = run_ga(self.workflow,self.vms,repair_ids,fixed,
                self.deadline,seed=self.seed,base_assignment={t:x.vm_id for t,x in initial.timings.items()})
        elif method == "gwo":
            repaired, objectives = run_gwo(self.workflow,self.vms,repair_ids,fixed,
                self.deadline,seed=self.seed,base_assignment={t:x.vm_id for t,x in initial.timings.items()})
        else:
            raise ValueError("method must be 'ga' or 'gwo'")
        for v in self.vms:
            v.available = old_availability[v.vm_id]
        return {
            "initial_makespan": initial.makespan(),
            "event_time": event.time,
            "failed_vm": event.vm_id,
            "completed_tasks": len(snapshot.completed),
            "affected_tasks": len(affected),
            "repair_tasks": len(repair_ids),
            "repaired_makespan": repaired.makespan(),
            "objectives": objectives,
            "schedule": repaired,
        }
