"""Verification engines: the only source of independently established results.

Extension point
---------------
An engine is any object with:

    name: str
    requires_exec: bool                       # runs external programs?
    def check_spec(self, spec: dict) -> list[str]     # static validation, returns error messages
    def run(self, spec: dict, ctx: Context) -> Result

and optionally:

    version: str                              # part of every result binding (default "1")
    def environment(self, spec, ctx) -> dict  # identity of external tools, part of the binding
    kinds: tuple[str, ...]                    # kinds it may establish; first is the default
    def inputs(self, spec: dict) -> list[str] # workspace-relative files the check reads

Kinds: ``integrity`` (an artifact equals a pinned digest) or ``semantic``
(a mathematical / behavioural property). A check may narrow its kind with
``"kind"`` within the engine's ``kinds``; extra input files are declared with
``"inputs": [...]`` and become part of the result binding.

Register third-party engines through the ``rlt_rv.engines`` entry-point group
(value: a zero-argument callable or class returning the engine), or at runtime
with :func:`register`.

Built-ins: ``sha256`` (artifact digest), ``command`` (argv, exit code, stdout
pattern), ``lean`` (``lake env lean FILE``), ``rlt`` (``rlt check FILE``),
``oxilean`` (a lean4export file through the RLT-OXI-001 OxiLean adapter; optional).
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
    evidence: dict | None = None  # structured, engine-specific provenance (e.g. RLT kernel identity)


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


def engine_kinds(engine) -> tuple[str, ...]:
    return tuple(getattr(engine, "kinds", ("semantic",)))


def check_kind(engine, spec: dict) -> str:
    return spec.get("kind", engine_kinds(engine)[0])


def check_environment(engine, spec: dict, ctx) -> dict:
    return dict(engine.environment(spec, ctx)) if hasattr(engine, "environment") else {}


def check_inputs(engine, spec: dict) -> list[str]:
    implied = list(engine.inputs(spec)) if hasattr(engine, "inputs") else []
    return sorted(set(implied + list(spec.get("inputs", []))))


def spec_errors(spec) -> list[str]:
    """Engine-independent validation plus the engine's own check_spec."""
    if not isinstance(spec, dict) or not isinstance(spec.get("engine"), str):
        return ["check needs an 'engine'"]
    try:
        eng = get_engine(spec["engine"])
    except RvError as exc:
        return [str(exc)]
    errs = []
    kinds = engine_kinds(eng)
    if "kind" in spec and spec["kind"] not in kinds:
        errs.append(f"{eng.name}: kind {spec['kind']!r} not in {list(kinds)}")
    ins = spec.get("inputs", [])
    if not isinstance(ins, list) or not all(isinstance(x, str) for x in ins):
        errs.append("'inputs' must be a list of workspace-relative paths")
    return errs + list(eng.check_spec(spec))


def get_engine(name: str) -> Engine:
    _load()
    if name not in _REGISTRY:
        raise RvError(f"unknown verification engine {name!r} (available: {', '.join(sorted(_REGISTRY))})")
    return _REGISTRY[name]


def available() -> list[str]:
    _load()
    return sorted(_REGISTRY)
