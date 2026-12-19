"""Strict JSON for RLT-RV ingress (RLT-SDK-004B, B1).

One value per key at every nesting level, finite numbers only, UTF-8 text. A violation raises
:class:`StrictJSONError`, a :class:`json.JSONDecodeError`, so every existing handler of malformed JSON
also handles an ambiguous or nonfinite document; nothing is ever resolved by keeping the last of two
keys. Each error carries a stable ``code``:

    JSON_DUPLICATE_KEY  an object names one key twice (at any depth)
    JSON_NONFINITE      NaN, Infinity, -Infinity, or a number that overflows to infinity
    JSON_INVALID        any other malformed document (including invalid UTF-8)

Finite non-integer numbers stay legal: input contracts decide where they are accepted.
"""

from __future__ import annotations

import json
import math
from typing import Any

DUPLICATE_KEY = "JSON_DUPLICATE_KEY"
NONFINITE = "JSON_NONFINITE"
INVALID = "JSON_INVALID"


class StrictJSONError(json.JSONDecodeError):
    def __init__(self, code: str, msg: str, doc: str = "", pos: int = 0):
        super().__init__(f"{code}: {msg}", doc, pos)
        self.code = code


class _Refused(ValueError):
    def __init__(self, code: str, msg: str):
        super().__init__(msg)
        self.code = code


def _unique(pairs: list) -> dict:
    out: dict = {}
    for k, v in pairs:
        if k in out:
            raise _Refused(DUPLICATE_KEY, f"duplicate key {k!r}")
        out[k] = v
    return out


def _constant(name: str) -> Any:
    raise _Refused(NONFINITE, f"nonfinite number {name}")


def _float(text: str) -> float:
    v = float(text)
    if not math.isfinite(v):
        raise _Refused(NONFINITE, f"number {text} is not finite")
    return v


def loads(data: str | bytes) -> Any:
    """Parse one JSON document strictly."""
    if isinstance(data, (bytes, bytearray)):
        try:
            data = bytes(data).decode("utf-8")
        except UnicodeDecodeError as exc:
            raise StrictJSONError(INVALID, f"not UTF-8 ({exc.reason} at byte {exc.start})") from None
    try:
        return json.loads(data, object_pairs_hook=_unique, parse_constant=_constant, parse_float=_float)
    except _Refused as exc:
        raise StrictJSONError(exc.code, str(exc), data, 0) from None
    except StrictJSONError:
        raise
    except json.JSONDecodeError as exc:
        raise StrictJSONError(INVALID, exc.msg, exc.doc, exc.pos) from None
