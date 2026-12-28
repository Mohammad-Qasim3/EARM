
from .schedule import heft_schedule
from .events import sample_failure
from .repair import analyse_disruption, build_repair_problem
from .optimization.ga import run_ga
from .optimization.gwo import run_gwo


class EARMPrototype:
    def __init__(self, workflow, vms, deadline, seed=7):
        self.workflow = workflow
        self.vms = vms
        self.deadline = deadline
        self.seed = seed

    def _validate_schedule(
        self,
        repaired,
        fixed,
        repair_ids,
        failure_time,
        failed_vm_id,
    ):
        """Validate the repaired schedule before accepting its results."""

        tolerance = 1e-9

        # 1. Check that every workflow task has a scheduled timing.
        print("\nValidating task coverage...")

        expected_tasks = set(self.workflow.tasks)
        scheduled_tasks = set(repaired.timings)

        missing_tasks = expected_tasks - scheduled_tasks

        assert not missing_tasks, (
            f"Schedule is missing tasks: {sorted(missing_tasks)}"
        )

        print("Task coverage validation passed.")

        # 2. Check that fixed task timings remain unchanged.
        print("\nValidating fixed task timings...")

        for tid, old_timing in fixed.items():
            assert tid in repaired.timings, (
                f"Fixed task {tid} is missing from repaired schedule."
            )

            new_timing = repaired.timings[tid]

            assert new_timing.vm_id == old_timing.vm_id, (
                f"VM assignment changed for fixed task {tid}."
            )

            assert abs(new_timing.start - old_timing.start) <= tolerance, (
                f"Start time changed for fixed task {tid}."
            )

            assert abs(new_timing.finish - old_timing.finish) <= tolerance, (
                f"Finish time changed for fixed task {tid}."
            )

        print("Fixed task validation passed.")

        # 3. Check that repaired tasks do not start before the failure event.
        print("\nValidating failure-time constraints...")

        for tid in repair_ids:
            timing = repaired.timings[tid]

            assert timing.start >= failure_time - tolerance, (
                f"Task {tid} starts before the failure time. "
                f"Start={timing.start}, failure={failure_time}"
            )

        print("Failure-time validation passed.")

        # 4. Check that repaired tasks are not assigned to the failed VM.
        print("\nValidating failed-VM exclusion...")

        for tid in repair_ids:
            timing = repaired.timings[tid]

            assert timing.vm_id != failed_vm_id, (
                f"Task {tid} is assigned to failed VM {failed_vm_id}."
            )

        print("Failed-VM exclusion validation passed.")

        # 5. Check workflow precedence constraints.
        print("\nValidating task precedence constraints...")

        for tid, task in self.workflow.tasks.items():
            task_timing = repaired.timings[tid]

            for parent_id in task.parents:
                parent_timing = repaired.timings[parent_id]

                assert (
                    task_timing.start >= parent_timing.finish - tolerance
                ), (
                    f"Precedence violation: Task {tid} starts before "
                    f"parent Task {parent_id} finishes."
                )

        print("Precedence validation passed.")

        # 6. Check that two tasks do not overlap on the same VM.
        print("\nValidating VM execution intervals...")

        for vm in self.vms:
            vm_tasks = [
                (tid, timing)
                for tid, timing in repaired.timings.items()
                if timing.vm_id == vm.vm_id
            ]

            vm_tasks.sort(key=lambda item: item[1].start)

            for (tid_a, timing_a), (tid_b, timing_b) in zip(
                vm_tasks, vm_tasks[1:]
            ):
                assert (
                    timing_b.start >= timing_a.finish - tolerance
                ), (
                    f"VM overlap detected on VM {vm.vm_id}: "
                    f"Task {tid_a} and Task {tid_b}."
                )

        print("VM non-overlap validation passed.")

    def run_once(
        self,
        method="ga",
        extended=False,
        disruption_fraction=0.35,
    ):
        """
        Execute one EARM experiment.

        Parameters
        ----------
        method : str
            Optimization method: 'ga' or 'gwo'.

        extended : bool
            Whether to use the extended repair neighbourhood.

        disruption_fraction : float
            Controls the sampled failure-event position.
        """

        # STEP 1: Generate the initial schedule.
        print("\n" + "=" * 60)
        print("EARM: EVENT-TRIGGERED WORKFLOW RESCHEDULING")
        print("=" * 60)

        print("\nSTEP 1: Generating initial HEFT-inspired schedule...")

        initial = heft_schedule(self.workflow, self.vms)

        initial_makespan = initial.makespan()

        print(f"Initial makespan: {initial_makespan:.6f}")

        # STEP 2: Generate the failure event.
        print("\nSTEP 2: Injecting VM failure...")

        event = sample_failure(
            initial,
            self.vms,
            disruption_fraction,
            self.seed,
        )

        print(f"Failure time: {event.time:.6f}")
        print(f"Failed VM: {event.vm_id}")

        # STEP 3: Analyze the workflow disruption.
        print("\nSTEP 3: Analyzing workflow disruption...")

        snapshot, affected = analyse_disruption(
            self.workflow,
            initial,
            event,
        )

        print(f"Completed tasks: {len(snapshot.completed)}")
        print(f"Interrupted tasks: {len(snapshot.interrupted)}")
        print(f"Affected tasks: {len(affected)}")

        # STEP 4: Identify repair tasks and fixed task timings.
        print("\nSTEP 4: Building repair problem...")

        repair_ids, fixed = build_repair_problem(
            self.workflow,
            initial,
            snapshot,
            affected,
            self.vms,
            extended,
        )

        print(f"Repair tasks: {len(repair_ids)}")
        print(f"Fixed tasks: {len(fixed)}")

        # Preserve the original VM availability states.
        old_availability = {
            vm.vm_id: vm.available
            for vm in self.vms
        }

        try:
            # STEP 5: Mark the failed VM as unavailable.
            failed_vm = next(
                vm for vm in self.vms
                if vm.vm_id == event.vm_id
            )

            failed_vm.available = False

            print("\nSTEP 5: Running repair optimization...")
            print(f"Selected optimizer: {method.upper()}")

            # Original VM assignments are used to calculate
            # schedule instability.
            base_assignment = {
                tid: timing.vm_id
                for tid, timing in initial.timings.items()
            }

            interrupted_ids = set(snapshot.interrupted)

            # STEP 6: Execute the selected optimizer.
            if method.lower() == "ga":

                repaired, objectives = run_ga(
                    self.workflow,
                    self.vms,
                    repair_ids,
                    fixed,
                    self.deadline,
                    seed=self.seed,
                    base_assignment=base_assignment,
                    failure_time=event.time,
                    interrupted_ids=interrupted_ids,
                    original_schedule=initial,
                )

            elif method.lower() == "gwo":

                repaired, objectives = run_gwo(
                    self.workflow,
                    self.vms,
                    repair_ids,
                    fixed,
                    self.deadline,
                    seed=self.seed,
                    base_assignment=base_assignment,
                    failure_time=event.time,
                    interrupted_ids=interrupted_ids,
                    original_schedule=initial,
                )

            else:
                raise ValueError(
                    "method must be either 'ga' or 'gwo'."
                )

            # STEP 7: Validate the repaired schedule.
            print("\nSTEP 7: Validating repaired schedule...")

            self._validate_schedule(
                repaired=repaired,
                fixed=fixed,
                repair_ids=repair_ids,
                failure_time=event.time,
                failed_vm_id=event.vm_id,
            )

            # STEP 8: Validate the four objective values.
            print("\nSTEP 8: Validating objective values...")

            assert len(objectives) == 4, (
                "Expected four objective values: "
                "makespan, recovery overhead, "
                "schedule instability, and deadline violation."
            )

            makespan, recovery_overhead, schedule_instability, deadline_violation = (
                objectives
            )

            objective_values = {
                "makespan": float(makespan),
                "recovery_overhead": float(recovery_overhead),
                "schedule_instability": float(schedule_instability),
                "deadline_violation": float(deadline_violation),
            }

            for name, value in objective_values.items():
                assert value >= 0, (
                    f"Objective {name} cannot be negative: {value}"
                )

            print("Objective validation passed.")

            # STEP 9: Display repaired schedule.
            print("\nSTEP 9: Repaired task assignments")
            print("-" * 60)

            for tid in sorted(repaired.timings):
                timing = repaired.timings[tid]

                print(
                    f"Task {tid:>3} | "
                    f"VM {timing.vm_id:>2} | "
                    f"Start: {timing.start:>10.4f} | "
                    f"Finish: {timing.finish:>10.4f}"
                )

            # STEP 10: Display final objective values.
            print("\nFinal objective values")
            print("-" * 60)

            for name, value in objective_values.items():
                print(f"{name.replace('_', ' ').title():<25}: {value:.6f}")

            print("\nEARM experiment completed successfully.")

            return {
                "method": method.lower(),
                "initial_makespan": initial_makespan,
                "event_time": event.time,
                "failed_vm": event.vm_id,
                "completed_tasks": len(snapshot.completed),
                "interrupted_tasks": len(snapshot.interrupted),
                "affected_tasks": len(affected),
                "repair_tasks": len(repair_ids),
                "repaired_makespan": repaired.makespan(),
                "recovery_overhead": objective_values[
                    "recovery_overhead"
                ],
                "schedule_instability": objective_values[
                    "schedule_instability"
                ],
                "deadline_violation": objective_values[
                    "deadline_violation"
                ],
                "objectives": objective_values,
                "schedule": repaired,
            }

        finally:
            # Always restore the original VM availability states.
            for vm in self.vms:
                vm.available = old_availability[vm.vm_id]
