"""Typed access to YAML configuration files.

Config files are loaded once and cached. Never edit config at runtime.
"""

from __future__ import annotations

import functools
import os
from typing import Any

import yaml

CONFIG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "configs")


@functools.lru_cache(maxsize=None)
def load_config(name: str) -> dict[str, Any]:
    path = os.path.join(CONFIG_DIR, f"{name}.yaml")
    with open(path, "r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict):
        raise ValueError(f"Config {name} must be a YAML mapping")
    return data


def weights() -> dict[str, float]:
    data = load_config("scoring_weights")
    return {str(k): float(v) for k, v in data["weights"].items()}


def thresholds() -> dict[str, Any]:
    return load_config("thresholds")


def security() -> dict[str, Any]:
    return load_config("security")