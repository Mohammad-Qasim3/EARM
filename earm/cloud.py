from .models import VM

def make_heterogeneous_vms(count=6):
    capacities = [500, 750, 1000, 1250, 1500, 2000]
    return [VM(i, capacities[i % len(capacities)]) for i in range(count)]

def execution_time(task, vm):
    if not vm.available:
        return float("inf")
    return task.length / (vm.mips * vm.slowdown)
