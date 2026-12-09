"""Regression tests for the v2 training counters (audit item A2)."""
import numpy as np

from dispatch.env import DispatchEnv
from dispatch.workload import stream_from_lists


class ListSampler:
    def __init__(self, streams):
        self.streams, self.k = streams, 0

    def __call__(self):
        s = self.streams[self.k % len(self.streams)]
        self.k += 1
        return s


def _stream():
    # job 0 starts automatically; jobs 1-3 queue behind it -> several agent decisions
    return stream_from_lists([0.0, 0.1, 0.2, 0.3], [2.0, 1.0, 0.5, 0.7], [10.0, 10.0, 10.0, 10.0])


def test_completed_counters_match_finished_episodes():
    env = DispatchEnv(ListSampler([_stream()]), reward_scale=1.0)
    for _ in range(3):
        env.reset()
        done = False
        while not done:
            _, _, term, trunc, _ = env.step(1)
            done = term or trunc
    c = env.counters
    assert c["environment_resets"] == 3 and c["episodes_started"] == 3
    assert c["episodes_completed"] == 3
    assert c["jobs_generated"] == 12 and c["jobs_started"] == 12 and c["jobs_completed"] == 12
    # every job is started either by the agent or automatically
    assert c["agent_decisions"] + c["automatic_dispatches"] == 12


def test_unfinished_episode_is_not_counted_as_completed():
    env = DispatchEnv(ListSampler([_stream()]), reward_scale=1.0)
    env.reset()
    env.step(1)            # one decision, episode still running
    env.reset()            # abandon it
    c = env.counters
    assert c["episodes_started"] == 2
    assert c["episodes_completed"] == 0
    assert c["jobs_completed"] == 0
    assert c["jobs_generated"] == 8
    # the original v1 counters keep their (started) semantics
    assert env.total_episodes == 2 and env.total_jobs == 8
    assert c["jobs_started"] < c["jobs_generated"]
