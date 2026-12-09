import math
import random

import pytest

from routing.services.fuel_optimizer import (
    NoFeasiblePlanError,
    plan_fuel_stops,
)


def brute_force_cost(miles, prices, trip, max_range, first):
    """Independent check: DP over (station, fuel) from a fixed first stop."""
    stops = list(range(first, len(miles))) + [None]
    best = {0: miles[first] * prices[first]}  # fuel -> cost at `first`
    for here, nxt in zip(stops, stops[1:]):
        gap = (trip if nxt is None else miles[nxt]) - miles[here]
        after: dict[int, float] = {}
        for fuel, cost in best.items():
            for buy in range(max_range - fuel + 1):
                if (left := fuel + buy - gap) >= 0:
                    total = cost + buy * prices[here]
                    after[left] = min(after.get(left, math.inf), total)
        best = after
    return min(best.values(), default=math.inf)


@pytest.mark.parametrize("seed", range(200))
def test_matches_brute_force(seed):
    rng = random.Random(seed)
    trip = rng.randint(5, 40)
    miles = sorted(rng.randint(0, trip - 1) for _ in range(8))
    prices = [rng.randint(1, 9) for _ in miles]
    window = [i for i, m in enumerate(miles) if m <= 3]
    expected = min(
        (brute_force_cost(miles, prices, trip, 10, i) for i in window),
        default=math.inf,
    )
    try:
        bought = plan_fuel_stops(miles, prices, trip, 10, 3)
    except NoFeasiblePlanError:
        assert expected == math.inf
        return
    assert sum(m * prices[i] for i, m in bought.items()) == expected
    assert sum(bought.values()) == trip


def test_buys_just_enough_to_reach_cheaper_station():
    assert plan_fuel_stops([0, 100], [3, 2], 300, 500, 50) == {0: 100, 1: 200}


def test_fills_up_when_nothing_cheaper_in_range():
    bought = plan_fuel_stops([0, 400, 800], [2, 4, 3], 1000, 500, 50)
    assert bought == {0: 500, 1: 300, 2: 200}


def test_stop_penalty_skips_tiny_purchases():
    miles, prices = [0, 10, 300], [3.00, 2.99, 3.00]
    assert len(plan_fuel_stops(miles, prices, 600, 500, 5)) == 3
    assert plan_fuel_stops(miles, prices, 600, 500, 5, 50) == {0: 500, 2: 100}


@pytest.mark.parametrize(
    "miles, match",
    [([80], "of the start"), ([0, 600], "exceeds the range")],
)
def test_infeasible(miles, match):
    with pytest.raises(NoFeasiblePlanError, match=match):
        plan_fuel_stops(miles, [3.0] * len(miles), 1000, 500, 50)
