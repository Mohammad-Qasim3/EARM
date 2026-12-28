"""Discrete-event execution simulator for EARM.

Version 1 supports DAG precedence, heterogeneous VMs, permanent VM failures,
interrupted-task restart, and event/task execution logs.  It deliberately does
not implement repair optimisation or DQN decisions yet.
"""

from __future__ import annotations

import heapq
import itertools
from collections import defaultdict
from dataclasses import dataclass
from typing import Dict, Iterable, Optional


@dataclass
class RuntimeVM:
    vm_id: int
    mips: float
    slowdown: float = 1.0
    status: str = "IDLE"  # IDLE, BUSY, FAILED
    running_task: Optional[int] = None


class DiscreteEventSimulator:
    """Execute a workflow by jumping from event to event on a simulated clock."""

    def __init__(self, workflow, vms, initial_schedule=None, disruptions=(), seed=7):
        if not vms:
            raise ValueError("At least one VM is required")

        self.workflow = workflow
        self.vms: Dict[int, RuntimeVM] = {}
        for vm in vms:
            if vm.mips <= 0 or vm.slowdown <= 0:
                raise ValueError("VM MIPS and slowdown must be positive")
            self.vms[vm.vm_id] = RuntimeVM(vm.vm_id, float(vm.mips),
                                           float(vm.slowdown))

        self.initial_schedule = initial_schedule
        self.preferred_vm = {}
        self.priority = {}
        if initial_schedule is not None:
            self.preferred_vm = {tid: timing.vm_id
                                 for tid, timing in initial_schedule.timings.items()}
            self.priority = {tid: timing.start
                             for tid, timing in initial_schedule.timings.items()}

        self.disruptions = sorted(disruptions, key=lambda x: x.time)
        self.seed = seed
        self.now = 0.0
        self._queue = []
        self._sequence = itertools.count()
        self._generation = defaultdict(int)

        self.task_status = {tid: "WAITING" for tid in workflow.tasks}
        self.task_start = {}
        self.task_finish = {}
        self.task_vm = {}
        self.interrupted_tasks = set()
        self.completed_tasks = set()
        self.failed_vms = set()
        self.event_log = []
        self.execution_log = []
        self.lost_execution_time = 0.0
        self.restart_count = 0

    def _push(self, time, priority, kind, vm_id=None, task_id=None, token=None):
        if time < self.now - 1e-12:
            raise ValueError("Cannot schedule an event in the past")
        heapq.heappush(self._queue, (float(time), priority,
                                    next(self._sequence), kind,
                                    vm_id, task_id, token))

    def _ready_tasks(self):
        ready = []
        for tid, task in self.workflow.tasks.items():
            if self.task_status[tid] != "WAITING":
                continue
            if all(parent in self.completed_tasks for parent in task.parents):
                ready.append(tid)
        return ready

    def _choose_vm(self, task_id):
        idle = [vm for vm in self.vms.values() if vm.status == "IDLE"]
        if not idle:
            return None
        preferred = self.preferred_vm.get(task_id)
        for vm in idle:
            if vm.vm_id == preferred:
                return vm
        task = self.workflow.tasks[task_id]
        return min(idle, key=lambda vm: task.length / (vm.mips * vm.slowdown))

    def _dispatch(self):
        """Start as many currently-ready tasks as there are idle VMs."""
        while True:
            ready = self._ready_tasks()
            if not ready:
                return
            ready.sort(key=lambda tid: (self.priority.get(tid, float("inf")), tid))
            started_one = False
            for tid in ready:
                vm = self._choose_vm(tid)
                if vm is None:
                    return
                self._start_task(tid, vm)
                started_one = True
                break
            if not started_one:
                return

    def _start_task(self, task_id, vm):
        task = self.workflow.tasks[task_id]
        duration = task.length / (vm.mips * vm.slowdown)
        self.task_status[task_id] = "RUNNING"
        self.task_start[task_id] = self.now
        self.task_vm[task_id] = vm.vm_id
        vm.status = "BUSY"
        vm.running_task = task_id
        self._generation[task_id] += 1
        token = self._generation[task_id]
        finish = self.now + duration
        self._push(finish, 1, "TASK_COMPLETE", vm.vm_id, task_id, token)
        self.event_log.append({"time": self.now, "event": "TASK_START",
                               "task_id": task_id, "vm_id": vm.vm_id,
                               "expected_finish": finish})

    def _handle_completion(self, vm_id, task_id, token):
        # A generation mismatch means this completion was invalidated by failure.
        if self._generation[task_id] != token:
            return
        vm = self.vms[vm_id]
        if vm.status != "BUSY" or vm.running_task != task_id:
            return
        self.task_status[task_id] = "COMPLETED"
        self.completed_tasks.add(task_id)
        self.task_finish[task_id] = self.now
        vm.status = "IDLE"
        vm.running_task = None
        self.execution_log.append({"task_id": task_id, "vm_id": vm_id,
                                   "start": self.task_start[task_id],
                                   "finish": self.now,
                                   "duration": self.now - self.task_start[task_id],
                                   "result": "COMPLETED"})
        self.event_log.append({"time": self.now, "event": "TASK_COMPLETE",
                               "task_id": task_id, "vm_id": vm_id})

    def _handle_failure(self, disruption):
        vm = self.vms.get(disruption.vm_id)
        if vm is None:
            raise ValueError(f"Disruption refers to unknown VM {disruption.vm_id}")
        if vm.status == "FAILED":
            return
        vm.status = "FAILED"
        self.failed_vms.add(vm.vm_id)
        interrupted = vm.running_task
        if interrupted is not None:
            tid = interrupted
            print("DEBUG - Failure time:", self.now)
            print("DEBUG - Task start time:", self.task_start[tid])
            # This V1 model restarts interrupted work from the beginning.
            elapsed = max(0.0, self.now - self.task_start[tid])
            self.lost_execution_time += elapsed
            self.restart_count += 1
            self._generation[tid] += 1  # invalidate its old completion event
            self.task_status[tid] = "WAITING"
            self.interrupted_tasks.add(tid)
            self.execution_log.append({"task_id": tid, "vm_id": vm.vm_id,
                                       "start": self.task_start[tid],
                                       "finish": self.now, "duration": elapsed,
                                       "result": "INTERRUPTED"})
            vm.running_task = None
        self.event_log.append({"time": self.now, "event": "VM_FAILURE",
                               "vm_id": vm.vm_id, "interrupted_task": interrupted})

    def run(self, max_events=1_000_000):
        """Run until all tasks complete or execution becomes impossible."""
        for index, disruption in enumerate(self.disruptions):
            if disruption.time < 0:
                raise ValueError("Disruption times must be non-negative")
            self._push(disruption.time, 0, "DISRUPTION", disruption.vm_id, index)

        self._dispatch()
        processed = 0
        while self._queue and len(self.completed_tasks) < len(self.workflow.tasks):
            if processed >= max_events:
                raise RuntimeError("Maximum event count exceeded")
            time, _, _, kind, vm_id, task_id, token = heapq.heappop(self._queue)
            self.now = time
            processed += 1
            if kind == "DISRUPTION":
                disruption = self.disruptions[task_id]
                self._handle_failure(disruption)
            elif kind == "TASK_COMPLETE":
                self._handle_completion(vm_id, task_id, token)
            self._dispatch()

        if len(self.completed_tasks) != len(self.workflow.tasks):
            unfinished = sorted(set(self.workflow.tasks) - self.completed_tasks)
            raise RuntimeError(
                "Workflow cannot finish: no future completion events remain. "
                f"Unfinished tasks: {unfinished}; failed VMs: {sorted(self.failed_vms)}"
            )

        return {
            "makespan": max(self.task_finish.values(), default=0.0),
            "completed_tasks": set(self.completed_tasks),
            "interrupted_tasks": set(self.interrupted_tasks),
            "failed_vms": set(self.failed_vms),
            "restart_count": self.restart_count,
            "lost_execution_time": self.lost_execution_time,
            "task_start": dict(self.task_start),
            "task_finish": dict(self.task_finish),
            "task_vm": dict(self.task_vm),
            "event_log": list(self.event_log),
            "execution_log": list(self.execution_log),
            "simulated_time": self.now,
        }
