from dataclasses import dataclass

import numpy as np

from .cache import Path


@dataclass(frozen=True)
class Session:
    id: int
    arrival: float
    prefix: Path
    initial: int
    growth: int
    gaps: tuple[float, ...]
    forecast: int
    output: int = 1

    def __post_init__(self):
        if self.arrival < 0 or min(self.initial, self.output, self.forecast) < 1:
            raise ValueError("invalid session dimensions")
        if self.gaps and (self.growth < self.output or min(self.gaps) < 0):
            raise ValueError("each successive prompt must include the previous output")

    def path(self, private: int) -> Path:
        return self.prefix + tuple(("session", self.id, i) for i in range(private))

    @property
    def peak(self) -> int:
        return len(self.prefix) + self.initial + len(self.gaps) * self.growth + self.output


def workload(seed: int, rate: float, horizon: float, *, turns: int = 8,
             initial: int = 64, growth: int = 4, think: float = 1.0,
             shared: int = 0, families: int = 4, cluster: int = 1,
             burst: tuple[float, float, int] | None = None,
             forecast_bias: int = 0, variable_growth: bool = False,
             family_depths: tuple[int, ...] | None = None) -> list[Session]:
    if not 0 <= shared < initial or min(rate, horizon, turns, families, cluster) <= 0:
        raise ValueError("invalid workload parameters")
    depths = family_depths if family_depths is not None else (shared,) * families
    if len(depths) != families or any(not 0 <= depth < initial for depth in depths):
        raise ValueError("invalid family depths")
    arrivals, attributes, labels, surge = [
        np.random.default_rng(stream) for stream in np.random.SeedSequence(seed).spawn(4)
    ]
    times = []
    time = arrivals.exponential(1 / rate)
    while time < horizon:
        times.append(time)
        time += arrivals.exponential(1 / rate)
    family_ids = labels.integers(families, size=len(times))
    if cluster > 1:
        batch = cluster * families
        for start in range(0, len(times), batch):
            family_ids[start:start + batch].sort()
    if burst:
        start, duration, count = burst
        times.extend(surge.uniform(start, start + duration, count))
        family_ids = np.concatenate((family_ids, surge.integers(families, size=count)))
    sessions = []
    for index, (time, family) in enumerate(zip(times, family_ids, strict=True)):
        prefix = tuple(("family", int(family), block) for block in range(depths[family]))
        step = int(attributes.integers(1, 2 * growth)) if variable_growth and growth > 0 else growth
        gaps = tuple(float(gap) for gap in attributes.exponential(think, turns - 1))
        forecast = max(1, initial - len(prefix) + (turns - 1) * growth + 1 + forecast_bias)
        sessions.append(Session(index, float(time), prefix, initial - len(prefix), step, gaps, forecast))
    return sorted(sessions, key=lambda session: (session.arrival, session.id))
