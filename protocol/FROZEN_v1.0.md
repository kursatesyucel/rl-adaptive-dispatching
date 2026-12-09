# Protocol v1.0 — FROZEN 2026-12-07 12:43

code_version (src+scripts+configs SHA-256/16): `e88688b530eea7cf`

| file | sha256 (16) |
|---|---|
| protocol/PROTOCOL.md | `d3608bf7a86fdd85` |
| configs/scenarios.yaml | `8d3d879585f92b98` |
| configs/hp_grid.yaml | `f3f22a6d7c7fc3c8` |
| configs/selected_hp.json | `f3e4740b2629934e` |
| configs/normalizer_normal.json | `dfdf5b9987981e41` |
| configs/normalizer_mixed.json | `3329cee2a01c850e` |

Selected HPs: DQN lr=5e-4, gamma=0.9 (others default); PPO ent_coef=0.01, gamma=0.9, lr=3e-4.
Main: 2 algos x 2 regimes x seeds 0-4, 300k decision steps, best-validation checkpoint (own regime), final ckpt as sensitivity.
Test streams (ns=3) evaluated once, after all 20 main runs complete. Any later change -> CHANGELOG.md.