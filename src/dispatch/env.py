"""Gymnasium environment: the agent picks a dispatching rule at each non-trivial decision epoch.

reward_k = -(1/C) * ∫_{tau_k}^{tau_{k+1}} Q_wait(t) dt   (exact, event-based)
terminated: all jobs completed.  truncated: technical decision cap only.
"""
from __future__ import annotations

from typing import Callable, Optional

import gymnasium as gym
import numpy as np

from .features import N_FEATURES, CLIP, Normalizer, raw_features
from .sim import DispatchSim
from .workload import JobStream, make_stream, NS_TRAIN


class StreamSampler:
    """Deterministic stream source: stream k = make_stream(spec, ns, scen_id, base + k)."""

    def __init__(self, spec: dict, ns: int = NS_TRAIN, scen_id: int = 0, run_seed: int = 0):
        self.spec, self.ns, self.scen_id = spec, ns, scen_id
        self.base = run_seed * 1_000_000
        self.k = 0

    def reseed(self, run_seed: int):
        self.base = run_seed * 1_000_000
        self.k = 0

    def __call__(self) -> JobStream:
        js = make_stream(self.spec, self.ns, self.scen_id, self.base + self.k)
        self.k += 1
        return js


class DispatchEnv(gym.Env):
    metadata = {"render_modes": []}

    def __init__(self, sampler: Callable[[], JobStream], normalizer: Optional[Normalizer] = None,
                 reward_scale: float = 1.0, skip_trivial: bool = True, max_decisions: int = 10**6):
        super().__init__()
        self.sampler = sampler
        self.norm = normalizer or Normalizer()
        self.C = float(reward_scale)
        self.skip_trivial = skip_trivial
        self.max_decisions = max_decisions
        self.action_space = gym.spaces.Discrete(3)
        self.observation_space = gym.spaces.Box(-CLIP, CLIP, shape=(N_FEATURES,), dtype=np.float32)
        self.sim: Optional[DispatchSim] = None
        # counters for budget reporting.
        # total_episodes / total_jobs are the ORIGINAL (v1) counters: incremented at reset, i.e. they
        # count episodes *started* and jobs *generated*. Kept unchanged for comparability with v1 runs.
        self.total_jobs = 0
        self.total_episodes = 0
        self.skipped_streams = 0
        self.component_decisions: dict = {}
        # v2 counters (audit item A2): separate started / completed quantities
        self.counters = dict(environment_resets=0, episodes_started=0, episodes_completed=0,
                             jobs_generated=0, jobs_started=0, jobs_completed=0,
                             agent_decisions=0, automatic_dispatches=0)
        self._ep_jobs_started_counted = 0

    def _obs(self):
        return self.norm(raw_features(self.sim))

    def reset(self, *, seed=None, options=None):
        super().reset(seed=seed)
        if seed is not None and hasattr(self.sampler, "reseed"):
            self.sampler.reseed(int(seed))
        while True:
            js = self.sampler()
            sim = DispatchSim(js, skip_trivial=self.skip_trivial, max_decisions=self.max_decisions)
            if sim.reset():
                break
            self.skipped_streams += 1  # no non-trivial decision in this stream (logged)
        self.sim = sim
        self._last_integral = sim.wait_integral
        self.total_episodes += 1
        self.total_jobs += js.n
        c = self.counters
        c["environment_resets"] += 1
        c["episodes_started"] += 1
        c["jobs_generated"] += js.n
        c["automatic_dispatches"] += sim.n_auto
        self._ep_jobs_started_counted = 0
        self._sync_started()
        self._comp = js.meta.get("component", js.meta.get("scenario"))
        info = {"pre_decision_wait": sim.wait_integral, "n_jobs": js.n, "component": self._comp}
        return self._obs(), info

    def _sync_started(self):
        """jobs_started counts every job whose service has begun in the current episode."""
        n_started = sum(1 for s in self.sim.start if s == s)  # not NaN
        self.counters["jobs_started"] += n_started - self._ep_jobs_started_counted
        self._ep_jobs_started_counted = n_started

    def step(self, action):
        sim = self.sim
        auto_before = sim.n_auto
        pending = sim.step(int(action))
        c = self.counters
        c["agent_decisions"] += 1
        c["automatic_dispatches"] += sim.n_auto - auto_before
        self._sync_started()
        if sim.done:
            c["episodes_completed"] += 1
            c["jobs_completed"] += sim.n_completed
            self._ep_jobs_started_counted = 0
        delta = sim.wait_integral - self._last_integral
        self._last_integral = sim.wait_integral
        reward = -delta / self.C
        terminated = sim.done
        truncated = sim.truncated and not sim.done
        self.component_decisions[self._comp] = self.component_decisions.get(self._comp, 0) + 1
        info = {"wait_integral": sim.wait_integral}
        if pending:
            obs = self._obs()
        else:
            obs = np.zeros(N_FEATURES, dtype=np.float32)
        return obs, float(reward), bool(terminated), bool(truncated), info
