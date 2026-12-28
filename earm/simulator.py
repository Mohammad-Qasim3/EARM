"""Coordinator for EARM failure-aware selective schedule repair."""

import math

from .schedule import heft_schedule
from .events import sample_failure
from .repair import analyse_disruption, build_repair_problem
from .optimization.ga import run_ga
from .optimization.gwo import run_gwo


class EARMPrototype:
    def __init__(
        self,
        workflow,
        vms,
        deadline,
        seed=7,
        ga_population=20,
        ga_generations=20,
        gwo_population=20,
        gwo_iterations=20,
    ):
        self.workflow = workflow
        self.vms = vms
        self.deadline = deadline
        self.seed = seed

        self.ga_population = int(ga_population)
        self.ga_generations = int(ga_generations)
        self.gwo_population = int(gwo_population)
        self.gwo_iterations = int(gwo_iterations)

    @staticmethod
    def _validate_repaired_schedule(
        workflow,
        repaired,
        fixed,
        failure_time,
        failed_vm_id,
        objectives,
        tolerance=1e-9,
    ):
        """Raise ValueError if the returned schedule is incomplete or infeasible."""
        expected_ids = set(workflow.tasks)
        actual_ids = set(repaired.timings)

        if actual_ids != expected_ids:
            missing = sorted(expected_ids - actual_ids)
            extra = sorted(actual_ids - expected_ids)
            raise ValueError(
                f"Schedule task coverage failed. Missing={missing}, extra={extra}"
            )

        # Completed tasks must retain their exact original timing records.
        for task_id, original_timing in fixed.items():
            if repaired.timings.get(task_id) != original_timing:
                raise ValueError(
                    f"Fixed completed task {task_id} changed during repair."
                )

        # Every task that is not fixed must be scheduled after the event
        # and must not use the failed VM.
        fixed_ids = set(fixed)
        for task_id, timing in repaired.timings.items():
            if task_id in fixed_ids:
                continue
            if timing.start < failure_time - tolerance:
                raise ValueError(
                    f"Repair task {task_id} starts before the failure time."
                )
            if timing.vm_id == failed_vm_id:
                raise ValueError(
                    f"Repair task {task_id} was assigned to failed VM "
                    f"{failed_vm_id}."
                )

        # Workflow precedence constraints.
        for task_id, task in workflow.tasks.items():
            task_timing = repaired.timings[task_id]
            for parent_id in task.parents:
                parent_timing = repaired.timings[parent_id]
                if parent_timing.finish > task_timing.start + tolerance:
                    raise ValueError(
                        f"Precedence violation: parent {parent_id} finishes "
                        f"after task {task_id} starts."
                    )

        # A VM cannot execute two tasks at overlapping times.
        by_vm = {}
        for timing in repaired.timings.values():
            by_vm.setdefault(timing.vm_id, []).append(
                (timing.start, timing.finish, timing.task_id)
            )

        for vm_id, intervals in by_vm.items():
            intervals.sort()
            for previous, current in zip(intervals, intervals[1:]):
                if previous[1] > current[0] + tolerance:
                    raise ValueError(
                        f"VM {vm_id} has overlapping tasks "
                        f"{previous[2]} and {current[2]}."
                    )

        if len(objectives) != 4:
            raise ValueError(
                "The optimizer must return exactly four objectives "
                "(makespan, recovery overhead, schedule instability, "
                "deadline violation)."
            )

        if not all(
            isinstance(value, (int, float)) and math.isfinite(value) and value >= 0
            for value in objectives
        ):
            raise ValueError("All four objective values must be finite and nonnegative.")

        # The returned objective values must agree with the returned schedule.
        if abs(float(objectives[0]) - repaired.makespan()) > tolerance:
            raise ValueError(
                "Makespan objective does not match the returned schedule."
            )

    def run_once(self, method="ga", extended=False, disruption_fraction=0.35):
        """Generate an initial schedule, inject one failure, and repair it."""
        method = method.lower()
        if method not in ("ga", "gwo"):
            raise ValueError("method must be 'ga' or 'gwo'")

        initial = heft_schedule(self.workflow, self.vms)
        event = sample_failure(
            initial,
            self.vms,
            disruption_fraction,
            self.seed,
        )

        snapshot, affected = analyse_disruption(
            self.workflow,
            initial,
            event,
        )

        repair_ids, fixed = build_repair_problem(
            self.workflow,
            initial,
            snapshot,
            affected,
            self.vms,
            extended,
        )

        vm_by_id = {vm.vm_id: vm for vm in self.vms}
        if event.vm_id not in vm_by_id:
            raise ValueError(f"Failure event references unknown VM {event.vm_id}.")

        old_availability = {
            vm.vm_id: vm.available
            for vm in self.vms
        }

        # Mark the failed VM unavailable only during candidate decoding.
        vm_by_id[event.vm_id].available = False

        base_assignment = {
            task_id: timing.vm_id
            for task_id, timing in initial.timings.items()
        }

        try:
            if method == "ga":
                repaired, objectives = run_ga(
                    self.workflow,
                    self.vms,
                    repair_ids,
                    fixed,
                    self.deadline,
                    population=self.ga_population,
                    generations=self.ga_generations,
                    seed=self.seed,
                    base_assignment=base_assignment,
                    failure_time=event.time,
                    interrupted_ids=snapshot.interrupted,
                    original_schedule=initial,
                )
            else:
                repaired, objectives = run_gwo(
                    self.workflow,
                    self.vms,
                    repair_ids,
                    fixed,
                    self.deadline,
                    population=self.gwo_population,
                    iterations=self.gwo_iterations,
                    seed=self.seed,
                    base_assignment=base_assignment,
                    failure_time=event.time,
                    interrupted_ids=snapshot.interrupted,
                    original_schedule=initial,
                )

            self._validate_repaired_schedule(
                self.workflow,
                repaired,
                fixed,
                event.time,
                event.vm_id,
                objectives,
            )
        finally:
            # Restore every VM even if optimization or validation fails.
            for vm in self.vms:
                vm.available = old_availability[vm.vm_id]

        return {
            "method": method,
            "initial_makespan": initial.makespan(),
            "event_time": event.time,
            "failed_vm": event.vm_id,
            "completed_tasks": len(snapshot.completed),
            "interrupted_tasks": len(snapshot.interrupted),
            "interrupted_task_ids": sorted(snapshot.interrupted),
            "affected_tasks": len(affected),
            "repair_tasks": len(repair_ids),
            "repaired_makespan": repaired.makespan(),
            "recovery_overhead": objectives[1],
            "schedule_instability": objectives[2],
            "deadline_violation": objectives[3],
            "objectives": tuple(objectives),
            "schedule": repaired,
        }

