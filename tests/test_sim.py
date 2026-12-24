import pytest

from kvsim.admission import Admission
from kvsim.cache import PrefixCache
from kvsim.engine import Costs, simulate
from kvsim.workload import Session, workload


def session(index, arrival=0, prefix=(), gaps=()):
    return Session(index, arrival, prefix, 2, 1, gaps, 4)


def test_private_followup_hits():
    result = simulate([session(0, gaps=(1,))], 8, 10)
    assert [row["hits"] for row in result["requests"]] == [0, 3]
    assert result["snapshots"][-1]["unfinished"] == 0


def test_eviction_removes_leaf_and_protects_shared_ancestor():
    root, left, right = (("family", i, 0) for i in range(3))
    cache = PrefixCache(2)
    assert cache.reserve((root, left)) == 0
    assert cache.reserve((root, right)) == 1
    assert cache.match((root, left)) == 1
    assert cache.evictions == 1


def test_eviction_forces_private_recomputation():
    result = simulate([session(0, gaps=(1,)), session(1, arrival=0.5)], 4, 10)
    assert result["requests"][-1]["private_recomputed"] == 2


def test_count_gate_releases_and_counts_external_backlog():
    result = simulate([session(0, gaps=(2,)), session(1)], 8, 10, "count", 1, window=1)
    assert result["snapshots"][1]["outside_gate"] == 1
    assert result["snapshots"][1]["unfinished"] == 2
    assert result["sessions"][1]["admission_wait"] == result["sessions"][0]["end"]


def test_warm_universal_prefix_reduction():
    prefix = (("family", 0, 0),)
    arrivals = [(0, 0), (1, 0.5)]
    private = [session(i, arrival, gaps=(1,)) for i, arrival in arrivals]
    shared = [session(i, arrival, prefix, (1,)) for i, arrival in arrivals]
    plain = simulate(private, 4, 10)
    warm = simulate(shared, 5, 10, warm=prefix, costs=Costs())
    assert warm["sessions"] == plain["sessions"]
    assert [row["private_hits"] for row in warm["requests"]] == [
        row["private_hits"] for row in plain["requests"]
    ]


def test_union_gate_retains_shared_charge_until_last_owner():
    prefix = (("family", 0, 0),)
    first, second = session(0, prefix=prefix), session(1, prefix=prefix)
    union, additive = Admission("union", 9), Admission("additive", 9)
    for gate in (union, additive):
        gate.acquire(first)
    assert union.fits(second) and not additive.fits(second)
    union.acquire(second)
    union.observe(first, 5)
    assert union.occupied == 10
    union.release(first)
    assert union.occupied == 5
    union.release(second)
    assert union.occupied == 0


def test_zero_sharing_gate_equivalence_and_seed():
    options = dict(seed=7, rate=1, horizon=20, initial=4)
    jobs = workload(**options)
    assert jobs == workload(**options)
    assert simulate(jobs, 45, 20, "union", 45) == simulate(jobs, 45, 20, "additive", 45)


def test_impossible_request_fails_early():
    with pytest.raises(ValueError, match="physical capacity"):
        simulate([session(0)], 2, 10)


def test_burst_preserves_base_sessions():
    options = dict(seed=7, rate=1, horizon=20, shared=2)
    base = workload(**options)
    burst = workload(**options, burst=(5, 2, 10))
    assert [job for job in burst if job.id < len(base)] == base


def test_memory_only_counterfactual_charges_rematerialized_shared_state():
    prefix = (("family", 0, 0),)
    jobs = [session(0, prefix=prefix, gaps=(3,)), Session(1, 0.5, (), 4, 1, (), 5),
            session(2, arrival=1, prefix=prefix)]
    result = simulate(jobs, 5, 10, costs=Costs(share_prefill=False))
    last = result["requests"][-1]
    assert last["id"] == 0 and last["shared_hits"] == 1
    assert last["prefill_blocks"] == last["prompt"]


def test_clustering_preserves_family_counts_and_base_trajectories():
    from collections import Counter

    options = dict(seed=8, rate=2, horizon=20, shared=2)
    mixed = workload(**options)
    clustered = workload(**options, cluster=4)
    assert Counter(job.prefix for job in mixed) == Counter(job.prefix for job in clustered)
    assert [(job.id, job.arrival, job.gaps) for job in mixed] == [
        (job.id, job.arrival, job.gaps) for job in clustered
    ]
