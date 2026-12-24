from collections import Counter

from .workload import Session


class Admission:
    def __init__(self, mode: str = "open", limit: int | None = None):
        if mode not in {"open", "count", "additive", "union"}:
            raise ValueError(f"unknown admission mode: {mode}")
        if mode != "open" and (limit is None or limit < 1):
            raise ValueError("admission limit must be positive")
        self.mode = mode
        self.limit = limit
        self.private: dict[int, int] = {}
        self.prefixes = Counter()
        self.private_total = 0
        self.logical_shared = 0

    def marginal(self, session: Session) -> int:
        if self.mode == "count":
            return 1
        if self.mode == "union":
            return session.forecast + sum(block not in self.prefixes for block in session.prefix)
        return session.forecast + len(session.prefix)

    @property
    def occupied(self) -> int:
        if self.mode == "count":
            return len(self.private)
        return self.private_total + (len(self.prefixes) if self.mode == "union" else self.logical_shared)

    def fits(self, session: Session) -> bool:
        return self.limit is None or self.occupied + self.marginal(session) <= self.limit

    def acquire(self, session: Session) -> None:
        self.private[session.id] = session.forecast
        self.private_total += session.forecast
        self.prefixes.update(session.prefix)
        self.logical_shared += len(session.prefix)

    def observe(self, session: Session, private: int) -> None:
        growth = max(0, private - self.private[session.id])
        self.private[session.id] += growth
        self.private_total += growth

    def release(self, session: Session) -> None:
        self.private_total -= self.private.pop(session.id)
        self.logical_shared -= len(session.prefix)
        for block in session.prefix:
            self.prefixes[block] -= 1
            if not self.prefixes[block]:
                del self.prefixes[block]
