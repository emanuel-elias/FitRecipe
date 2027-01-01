"""Loads models.yaml and expands ${VAR:-default}."""

import os
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

ROOT = Path(os.environ.get("FIT_ROOT", "."))


def _load_env(path: Path) -> None:
    """Reads KEY=value lines. What is already set in the environment wins."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        name, separator, value = line.strip().removeprefix("export ").partition("=")
        if separator and not name.startswith("#") and value.strip():
            if not os.environ.get(name.strip()):
                os.environ[name.strip()] = value.strip().strip("\"'")


_load_env(ROOT / ".env")
DB = Path(os.environ.get("FIT_DB") or ROOT / "data/recipes.db").expanduser()
CACHE = ROOT / ".cache"
DEFAULT_PROFILE = os.environ.get("FIT_PROFILE") or "ollama"
ROLES = ("planner", "writer", "verifier")


@dataclass
class Profile:
    """A ladder of models for each role, from lighter to stronger."""

    name: str
    description: str
    ladders: dict[str, list[str]]
    embeddings: str | None = None


@dataclass
class Config:
    """The contents of models.yaml."""

    providers: dict[str, dict]
    profiles: dict[str, Profile]
    prices: dict[str, list[float]] = field(default_factory=dict)

    def profile(self, name: str) -> Profile:
        if name not in self.profiles:
            raise ValueError(f"unknown profile {name!r}; choose from {', '.join(self.profiles)}")
        return self.profiles[name]


def _expand(text: str) -> str:
    return re.sub(
        r"\$\{(\w+)(?::-([^}]*))?\}", lambda m: os.environ.get(m[1]) or (m[2] or ""), text
    )


def split_ref(ref: str) -> tuple[str, str]:
    """'ollama:qwen3.5:4b' -> ('ollama', 'qwen3.5:4b')"""
    provider, _, model = ref.partition(":")
    return provider, model


def load_config(path: Path | None = None) -> Config:
    """Reads models.yaml. Raises ValueError if a profile uses an unknown provider."""
    raw = yaml.safe_load(_expand((path or ROOT / "models.yaml").read_text(encoding="utf-8")))
    profiles = {}
    for name, p in raw["profiles"].items():
        ladders = {role: [r for r in p[role] if split_ref(r)[1]] for role in ROLES}
        for role, ladder in ladders.items():
            for ref in ladder:
                if split_ref(ref)[0] not in raw["providers"]:
                    raise ValueError(f"{name}.{role}: unknown provider in {ref!r}")
        profiles[name] = Profile(name, p.get("description", ""), ladders, p.get("embeddings"))
    return Config(raw["providers"], profiles, raw.get("prices") or {})
