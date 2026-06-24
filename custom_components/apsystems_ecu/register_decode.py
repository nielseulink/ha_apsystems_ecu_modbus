"""Register decoding helpers without Home Assistant dependencies."""

from __future__ import annotations

import math
import struct


def float32(regs: list[int]) -> float:
    """Decode two big-endian uint16 registers as IEEE754 float32."""
    return struct.unpack(">f", struct.pack(">HH", *regs))[0]


def sanitize(value: float | None) -> float | None:
    """Return None for NaN/Inf values."""
    if value is None:
        return None
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return None
    return value
