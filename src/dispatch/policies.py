"""Policies used in evaluation. All expose  reset(stream_idx) and act(sim) -> rule."""
from __future__ import annotations

import numpy as np

from .features import raw_features, Normalizer
from .workload import BASE_ENTROPY, NS_ACTION


class FixedRule:
    def __init__(self, rule: int, name: str):
        self.rule, self.name = rule, name

    def reset(self, stream_idx: int, scen_id: int = 0):
        pass

    def act(self, sim) -> int:
        return self.rule


class RandomRule:
    """Uniform over {FIFO, SPT, EDD} at each decision. Action RNG is independent of the
    workload RNG: seeded by (BASE, NS_ACTION, seed, scen_id, stream_idx)."""

    def __init__(self, seed: int = 0, name: str = "RandomRule"):
        self.seed, self.name = seed, name
        self.rng = None

    def reset(self, stream_idx: int, scen_id: int = 0):
        self.rng = np.random.default_rng(
            np.random.SeedSequence([BASE_ENTROPY, NS_ACTION, self.seed, scen_id, stream_idx]))

    def act(self, sim) -> int:
        return int(self.rng.integers(3))


class SB3Policy:
    """Greedy evaluation of an SB3 model (DQN: argmax Q, eps=0; PPO: argmax pi).
    Learning and exploration are off."""

    def __init__(self, model, normalizer: Normalizer, name: str):
        import torch
        self.model, self.norm, self.name = model, normalizer, name
        self.torch = torch
        model.policy.set_training_mode(False)

    def reset(self, stream_idx: int, scen_id: int = 0):
        pass

    def act(self, sim) -> int:
        obs = self.norm(raw_features(sim))
        a, _ = self.model.predict(obs, deterministic=True)
        return int(a)
