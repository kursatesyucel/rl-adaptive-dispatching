"""Run metadata: code version hash, package versions, safe (non-overwriting) writes."""
from __future__ import annotations

import hashlib
import json
import platform
from importlib.metadata import version, PackageNotFoundError
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def code_version() -> str:
    h = hashlib.sha256()
    files = sorted((ROOT / "src").rglob("*.py")) + sorted((ROOT / "scripts").glob("*.py")) + \
        sorted((ROOT / "configs").glob("*.yaml"))
    for f in files:
        h.update(f.relative_to(ROOT).as_posix().encode())
        h.update(f.read_bytes())
    return h.hexdigest()[:16]


def package_versions() -> dict:
    out = {"python": platform.python_version()}
    for p in ("gymnasium", "stable_baselines3", "torch", "numpy", "pandas", "scipy"):
        try:
            out[p] = version(p)
        except PackageNotFoundError:
            out[p] = None
    return out


def write_new(path: Path, obj):
    """Write JSON; refuse to overwrite raw results."""
    path = Path(path)
    if path.exists():
        raise FileExistsError(f"refusing to overwrite {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as fh:
        json.dump(obj, fh, indent=1, default=str)


def update_json(path: Path, **kw):
    """Update run.json (status fields only — run.json is mutable metadata, not raw results)."""
    path = Path(path)
    d = json.loads(path.read_text()) if path.exists() else {}
    d.update(kw)
    path.write_text(json.dumps(d, indent=1, default=str))
