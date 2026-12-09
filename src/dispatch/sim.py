"""Event-driven single-server, non-preemptive dispatching simulator.

Simultaneous-event order at time t (protocol 1.1):
  1) the running job completing at t finishes (server becomes free),
  2) all jobs with arrival_time == t join the queue in job_id order,
  3) only then, if the server is idle and the queue is non-empty, a job is started.
Trivial decisions (exactly one queued job) are auto-dispatched (protocol D1) unless
`skip_trivial=False`.

The waiting-count integral  ∫ Q_wait(t) dt  is accumulated exactly over the
piecewise-constant queue-length function between events.
"""
from __future__ import annotations

import numpy as np

from .workload import JobStream

FIFO, SPT, EDD = 0, 1, 2
RULE_NAMES = ("FIFO", "SPT", "EDD")


def select(rule: int, queue: list, arr, p, due) -> int:
    """Return the job index chosen by `rule` from `queue` (list of job indices).
    Ties: earlier arrival_time, then smaller job_id."""
    if rule == FIFO:
        return min(queue, key=lambda j: (arr[j], j))
    if rule == SPT:
        return min(queue, key=lambda j: (p[j], arr[j], j))
    if rule == EDD:
        return min(queue, key=lambda j: (due[j], arr[j], j))
    raise ValueError(rule)


class DispatchSim:
    def __init__(self, stream: JobStream, skip_trivial: bool = True, max_decisions: int = 10**6):
        self.s = stream
        self.arr = stream.arrival.tolist()
        self.p = stream.processing.tolist()          # TRUE processing times (service only)
        # processing times as seen by rules and observations; identical object when information is exact
        self.p_obs = self.p if stream.p_est is None else np.asarray(stream.p_est, float).tolist()
        self.due = stream.due.tolist()
        self.n = stream.n
        self.skip_trivial = skip_trivial
        self.max_decisions = max_decisions
        self.start = [np.nan] * self.n
        self.completion = [np.nan] * self.n
        self.t = 0.0
        self.next_arr = 0          # index of next job not yet arrived
        self.queue: list[int] = []
        self.running = -1
        self.run_end = np.inf
        self.n_completed = 0
        self.n_decisions = 0       # agent (non-trivial) decisions
        self.n_auto = 0            # auto-dispatched trivial starts
        self.wait_integral = 0.0   # total ∫Q_wait
        self.max_queue = 0
        self.done = False
        self.truncated = False

    # --- internal helpers -------------------------------------------------
    def _advance_time(self, t_new: float):
        assert t_new >= self.t - 1e-12, (t_new, self.t)
        self.wait_integral += len(self.queue) * (t_new - self.t)
        self.t = t_new

    def _admit_arrivals_upto(self, t: float, inclusive: bool):
        arr = self.arr
        while self.next_arr < self.n and (arr[self.next_arr] < t or (inclusive and arr[self.next_arr] == t)):
            a = arr[self.next_arr]
            self._advance_time(a)
            self.queue.append(self.next_arr)
            self.next_arr += 1
        if len(self.queue) > self.max_queue:
            self.max_queue = len(self.queue)

    def _start(self, j: int):
        self.queue.remove(j)
        assert self.running == -1, "server already busy"
        assert self.t >= self.arr[j] - 1e-12, "job started before arrival"
        self.start[j] = self.t
        self.running = j
        self.run_end = self.t + self.p[j]

    def advance(self):
        """Run events until the next non-trivial decision epoch or episode end.
        Returns True if a decision is pending, False if the episode ended."""
        while True:
            if self.running >= 0:
                tc = self.run_end
                # arrivals strictly before completion
                self._admit_arrivals_upto(tc, inclusive=False)
                self._advance_time(tc)
                # (1) completion
                j = self.running
                self.completion[j] = tc
                self.running = -1
                self.run_end = np.inf
                self.n_completed += 1
                # (2) arrivals exactly at tc
                self._admit_arrivals_upto(tc, inclusive=True)
            else:
                if not self.queue:
                    if self.next_arr >= self.n:
                        self.done = True
                        return False
                    # idle: jump to next arrival, admit all arrivals at that instant
                    self._admit_arrivals_upto(self.arr[self.next_arr], inclusive=True)
            # (3) server idle here
            if not self.queue:
                continue
            if len(self.queue) == 1 and self.skip_trivial:
                self.n_auto += 1
                self._start(self.queue[0])
                continue
            return True

    def reset(self) -> bool:
        return self.advance()

    def candidates(self):
        return [select(r, self.queue, self.arr, self.p_obs, self.due) for r in (FIFO, SPT, EDD)]

    def step(self, rule: int) -> bool:
        """Apply `rule` at the pending decision; advance to next decision.
        Returns True if another decision is pending."""
        assert not self.done and self.running == -1 and self.queue
        j = select(int(rule), self.queue, self.arr, self.p_obs, self.due)
        return self.step_job(j)

    def step_job(self, j: int) -> bool:
        """v2: start a specific queued job (used by baselines outside the 3-rule action space)."""
        assert not self.done and self.running == -1 and j in self.queue
        self._start(j)
        self.n_decisions += 1
        if self.n_decisions >= self.max_decisions:
            self.truncated = True
            return False
        return self.advance()

    def clone(self) -> "DispatchSim":
        """v2: independent copy of the dynamic state (static job data are shared, read-only)."""
        c = object.__new__(DispatchSim)
        c.__dict__.update(self.__dict__)
        c.start = list(self.start)
        c.completion = list(self.completion)
        c.queue = list(self.queue)
        return c

    # --- results ------------------------------------------------------------
    def job_table(self) -> dict:
        return {
            "job_id": np.arange(self.n),
            "arrival_time": np.asarray(self.arr),
            "processing_time": np.asarray(self.p),
            "due_date": np.asarray(self.due),
            "start_time": np.asarray(self.start),
            "completion_time": np.asarray(self.completion),
        }


def run_policy(stream: JobStream, choose, skip_trivial: bool = True):
    """Run a full episode. `choose(sim) -> rule`. Returns the finished simulator."""
    sim = DispatchSim(stream, skip_trivial=skip_trivial)
    pending = sim.reset()
    while pending:
        pending = sim.step(choose(sim))
    return sim
