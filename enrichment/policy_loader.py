from functools import lru_cache
from pathlib import Path

import yaml


@lru_cache(maxsize=1)
def load_policy(path: str) -> dict:
    p = Path(path)
    if not p.exists():
        return {}
    with p.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}
