from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Sample:
    xyz: tuple[float, float, float]
    stamp_s: float


class ObjectTracker:
    def __init__(self) -> None:
        self._latest: Sample | None = None

    @property
    def has_sample(self) -> bool:
        return self._latest is not None

    def update(self, xyz: tuple[float, float, float], stamp_s: float) -> None:
        self._latest = Sample(xyz=xyz, stamp_s=stamp_s)

    def latest(self, now_s: float, max_age_s: float) -> Sample | None:
        if self._latest is None:
            return None
        if now_s - self._latest.stamp_s > max_age_s:
            return None
        return self._latest

    def newer_than(self, stamp_s: float) -> Sample | None:
        if self._latest is None or self._latest.stamp_s <= stamp_s:
            return None
        return self._latest
