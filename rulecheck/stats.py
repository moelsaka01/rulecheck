"""Per-rule statistics: Wilson intervals, verdicts, and the with/without-file difference (Newcombe hybrid score)."""
from __future__ import annotations

import math

Z = 1.959964


def wilson(k: int, n: int, z: float = Z) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def newcombe(k1: int, n1: int, k2: int, n2: int) -> tuple[float, float, float]:
    """Difference p1 - p2 with Newcombe's hybrid score interval (method 10)."""
    if n1 == 0 or n2 == 0:
        return (float("nan"), -1.0, 1.0)
    p1, p2 = k1 / n1, k2 / n2
    l1, u1 = wilson(k1, n1)
    l2, u2 = wilson(k2, n2)
    d = p1 - p2
    lo = d - math.sqrt((p1 - l1) ** 2 + (u2 - p2) ** 2)
    hi = d + math.sqrt((u1 - p1) ** 2 + (p2 - l2) ** 2)
    return (d, lo, hi)


def verdict(k: int, n: int, loaded_runs: int) -> str:
    """followed / ignored / uncertain / never loaded / not triggered (no applicable run)."""
    if n == 0:
        return "not triggered"
    if loaded_runs == 0:
        return "never loaded"
    lo, hi = wilson(k, n)
    if hi < 0.5:
        return "ignored"
    if lo > 0.5:
        return "followed"
    return "uncertain"


def file_effect(kw: int, nw: int, ko: int, no: int) -> str:
    """Does the instruction file change behaviour? Compares WITH (kw/nw) and WITHOUT (ko/no) compliance."""
    if nw == 0 or no == 0:
        return "n/a"
    d, lo, hi = newcombe(kw, nw, ko, no)
    if lo > 0:
        return "file helps"
    if hi < 0:
        return "file hurts"
    if wilson(ko, no)[0] > 0.5:
        return "followed anyway"
    return "no detectable effect"


if __name__ == "__main__":
    for n in (3, 5, 10):
        print(n, [(k, verdict(k, n, 1), tuple(round(x, 2) for x in wilson(k, n))) for k in range(n + 1)])
