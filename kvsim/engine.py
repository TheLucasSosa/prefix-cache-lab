from collections import deque
from dataclasses import dataclass

import simpy

from .admission import Admission
from .cache import Path, PrefixCache
from .workload import Session


@dataclass(frozen=True)
class Costs:
    fixed: float = 0.01
    prefill: float = 0.01
    decode: float = 0.05
    share_prefill: bool = True


def simulate(sessions: list[Session], capacity: int, horizon: float,
             mode: str = "open", limit: int | None = None, *,
             costs: Costs = Costs(), warm: Path = (), window: float = 25,
             cache_enabled: bool = True) -> dict:
    if min(capacity, horizon, window, costs.decode) <= 0 or min(costs.fixed, costs.prefill) < 0:
        raise ValueError("invalid simulation parameters")
    if len({session.id for session in sessions}) != len(sessions):
        raise ValueError("session IDs must be unique")
    cache = PrefixCache(capacity)
    cache.reserve(warm)
    gate = Admission(mode, limit)
    if any(session.peak > capacity for session in sessions):
        raise ValueError("session peak exceeds physical capacity")
    if mode in {"union", "additive"} and any(
        session.forecast + len(session.prefix) > limit for session in sessions
    ):
        raise ValueError("session forecast exceeds admission budget")

    env = simpy.Environment()
    compute = simpy.Resource(env)
    waiting = deque()
    requests, completed, snapshots = [], [], []
    offered = 0
    union_only_heads = set()

    def admit():
        while waiting:
            candidate = waiting[0]
            if mode in {"additive", "union"}:
                unique = len(gate.prefixes.keys() | set(candidate.prefix))
                physical = gate.private_total + candidate.forecast + unique
                logical = gate.private_total + candidate.forecast + gate.logical_shared + len(candidate.prefix)
                if physical <= limit < logical:
                    union_only_heads.add(candidate.id)
            if not gate.fits(candidate):
                break
            session = waiting.popleft()
            gate.acquire(session)
            env.process(serve(session))

    def serve(session):
        admitted = env.now
        previous_private = 0
        previous_shared = ()
        for turn in range(len(session.gaps) + 1):
            private = session.initial + turn * session.growth
            prompt = session.path(private)
            ready = env.now
            with compute.request() as ticket:
                yield ticket
                gate.observe(session, private + session.output)
                path = session.path(private + session.output)
                hits = min(len(prompt), cache.reserve(path)) if cache_enabled else 0
                shared_hits = min(hits, len(session.prefix))
                private_hits = hits - shared_hits
                charged = len(prompt) - hits
                if not costs.share_prefill and cache_enabled:
                    for index, block in enumerate(session.prefix[:shared_hits]):
                        if index >= len(previous_shared) or cache.generation[block] != previous_shared[index]:
                            charged += shared_hits - index
                            break
                    previous_shared = tuple(cache.generation[block] for block in session.prefix)
                prefill = costs.fixed + costs.prefill * charged
                first = env.now + prefill + costs.decode
                yield env.timeout(prefill + costs.decode * session.output)
                requests.append({
                    "id": session.id, "turn": turn, "ready": ready,
                    "end": env.now, "ttft": first - ready, "prompt": len(prompt),
                    "hits": hits, "shared_hits": shared_hits, "private_hits": private_hits,
                    "private_prompt": private,
                    "private_recomputed": max(0, min(private, previous_private) - private_hits),
                    "prefill_blocks": charged,
                })
            previous_private = private + session.output
            if turn < len(session.gaps):
                yield env.timeout(session.gaps[turn])
        completed.append({
            "id": session.id, "end": env.now, "latency": env.now - session.arrival,
            "admission_wait": admitted - session.arrival,
        })
        gate.release(session)
        admit()

    def arrivals():
        nonlocal offered
        for session in sorted(sessions, key=lambda item: (item.arrival, item.id)):
            yield env.timeout(session.arrival - env.now)
            offered += 1
            waiting.append(session)
            admit()

    def sample(time):
        snapshots.append({
            "time": time, "offered": offered, "completed": len(completed),
            "unfinished": offered - len(completed), "outside_gate": len(waiting),
            "resident": len(cache.parents), "reserved": gate.occupied,
            "evictions": cache.evictions, "union_only_heads": len(union_only_heads),
        })

    def monitor():
        while True:
            sample(env.now)
            yield env.timeout(window)

    env.process(arrivals())
    env.process(monitor())
    env.run(until=horizon)
    sample(horizon)
    return {"requests": requests, "sessions": completed, "snapshots": snapshots}
