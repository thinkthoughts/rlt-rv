"""Verification engines: the only source of independently established results.

Extension point
---------------
An engine is any object with:

    name: str
    requires_exec: bool                       # runs external programs?
    def check_spec(self, spec: dict) -> list[str]     # static validation, returns error messages
    def run(self, spec: dict, ctx: Context) -> Result

Register third-party engines through the ``rlt_rv.engines`` entry-point group
(value: a zero-argument callable or class returning the engine), or at runtime
with :func:`register`.

Built-ins: ``sha256`` (artifact digest), ``command`` (argv, exit code, stdout
pattern), ``lean`` (``lake env lean FILE``), ``rlt`` (``rlt check FILE``).
Engines that run programs need ``--allow-exec``; without it they report BLOCKED.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

from ..util import RvError


@dataclass
class Result:
    status: str  # PASS | FAIL | BLOCKED
    detail: str
    log: str = ""


@dataclass
class Context:
    workspace: Path
    assets: Path
    allow_exec: bool = False
    asset_hashes: dict = field(default_factory=dict)
    default_timeout: int = 900


class Engine(Protocol):
    name: str
    requires_exec: bool

    def check_spec(self, spec: dict) -> list[str]: ...

    def run(self, spec: dict, ctx: Context) -> Result: ...


_REGISTRY: dict[str, Engine] = {}
_LOADED = False


def register(engine: Engine) -> None:
    _REGISTRY[engine.name] = engine


def _load() -> None:
    global _LOADED
    if _LOADED:
        return
    _LOADED = True
    from .builtin import BUILTIN_ENGINES

    for e in BUILTIN_ENGINES:
        register(e)
    try:
        from importlib.metadata import entry_points

        for ep in entry_points(group="rlt_rv.engines"):
            obj = ep.load()
            eng = obj() if callable(obj) and not hasattr(obj, "run") else obj
            register(eng)
    except Exception:  # pragma: no cover - plugin failures must not break built-ins
        pass


def get_engine(name: str) -> Engine:
    _load()
    if name not in _REGISTRY:
        raise RvError(f"unknown verification engine {name!r} (available: {', '.join(sorted(_REGISTRY))})")
    return _REGISTRY[name]


def available() -> list[str]:
    _load()
    return sorted(_REGISTRY)
