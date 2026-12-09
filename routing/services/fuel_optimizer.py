"""Cheapest fuel plan along a route, by dynamic programming.

State: fuel in the tank (whole miles of range, 0..max_range) on leaving
each station, in route order. At each station the truck buys nothing,
or tops up to any level and pays a fixed ``stop_penalty`` (time cost
of a stop). Minimizing fuel cost plus penalties stops the plan from
splitting fuel into many tiny purchases. One numpy pass per station
keeps it fast (~350 stations x 501 fuel levels).

The truck starts empty and makes its first stop within
``start_window`` miles; miles driven to that stop get billed at its
price, so the plan pays for every mile of the trip.
"""

from collections.abc import Sequence

import numpy as np


class NoFeasiblePlanError(Exception):
    """No station near the start, or a gap longer than the range."""


def plan_fuel_stops(
    miles: Sequence[float],
    prices: Sequence[float],
    trip_miles: float,
    max_range: int,
    start_window: float,
    stop_penalty: float = 0.0,
) -> dict[int, float]:
    """Return {candidate index: miles of range to buy there}.

    ``miles`` must be sorted ascending. ``stop_penalty`` is in the same
    unit as price x miles (dollars per gallon x miles of range).
    """
    pos = [round(m) for m in miles if m <= trip_miles]
    trip, fuel = round(trip_miles), np.arange(max_range + 1)
    if not pos or pos[0] > start_window:
        raise NoFeasiblePlanError(
            f"No fuel station within {start_window:.0f} miles of the start."
        )
    arrive = np.full(max_range + 1, np.inf)
    sources, seeded = [], []
    for j, here in enumerate(pos):
        seed = here * prices[j] if here <= start_window else np.inf
        seeded.append(seed < arrive[0])
        arrive[0] = min(arrive[0], seed)
        # Top up from arrival level f to f' costs (f' - f) * price.
        best = np.minimum.accumulate(arrive - fuel * prices[j])
        from_level = np.maximum.accumulate(
            np.where(arrive - fuel * prices[j] == best, fuel, 0)
        )
        topped = best + fuel * prices[j] + stop_penalty
        sources.append(np.where(arrive <= topped, fuel, from_level))
        depart = np.minimum(arrive, topped)
        gap = (pos[j + 1] if j + 1 < len(pos) else trip) - here
        arrive = np.full(max_range + 1, np.inf)
        if gap <= max_range:
            arrive[: max_range + 1 - gap] = depart[gap:]
    if not np.isfinite(arrive[0]):
        raise NoFeasiblePlanError("A gap between stations exceeds the range.")
    return _purchases(pos, trip, sources, seeded)


def _purchases(
    pos: list[int], trip: int, sources: list[np.ndarray], seeded: list[bool]
) -> dict[int, float]:
    """Walk the choices back from the destination, arriving empty."""
    bought: dict[int, float] = {}
    level = trip - pos[-1]
    for j in range(len(pos) - 1, -1, -1):
        arrived = int(sources[j][level])
        if level > arrived:
            bought[j] = float(level - arrived)
        if arrived == 0 and seeded[j]:
            bought[j] = bought.get(j, 0.0) + pos[j]
            return bought
        level = arrived + pos[j] - pos[j - 1]
    raise NoFeasiblePlanError("No start station on the cheapest path.")
