from config import *
from earm.workflow import Workflow
from earm.cloud import make_heterogeneous_vms
from earm.simulator import EARMPrototype

def main():
    workflow = Workflow.synthetic(NUM_TASKS, SEED)
    vms = make_heterogeneous_vms(NUM_VMS)
    # Baseline deadline: factor times the initial HEFT makespan.
    from earm.schedule import heft_schedule
    initial = heft_schedule(workflow,vms)
    deadline = initial.makespan()*DEADLINE_FACTOR
    for method in ("ga","gwo"):
        # Re-create VMs for independent runs.
        result = EARMPrototype(workflow,make_heterogeneous_vms(NUM_VMS),
                               deadline,SEED).run_once(method=method)
        print(f"\\n{method.upper()} repair")
        for key,value in result.items():
            if key != "schedule":
                print(f"{key}: {value}")

if __name__ == "__main__":
    main()
