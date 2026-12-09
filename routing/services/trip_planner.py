"""Plan a trip: one routing call, corridor stations, cheapest stops."""

import hashlib
from dataclasses import dataclass

from django.conf import settings
from django.core.cache import cache

from routing.adapters.osrm import fetch_route
from routing.repository.stations import get_station_set
from routing.services.corridor import RouteStation, stations_along_route
from routing.services.fuel_optimizer import plan_fuel_stops
from routing.services.geo import thin
from routing.services.locations import Location, resolve_location


@dataclass(frozen=True)
class FuelStop:
    """A planned purchase."""

    place: RouteStation
    gallons: float
    cost: float


@dataclass(frozen=True)
class TripPlan:
    """Everything the API returns for one trip."""

    start: Location
    finish: Location
    distance_miles: float
    duration_hours: float
    geometry: list[tuple[float, float]]
    stops: list[FuelStop]
    stations_in_corridor: int

    @property
    def total_cost(self) -> float:
        """Money spent on fuel for the whole trip."""
        return sum(s.cost for s in self.stops)

    @property
    def total_gallons(self) -> float:
        """Gallons bought for the whole trip."""
        return sum(s.gallons for s in self.stops)


def plan_trip(start: str, finish: str) -> tuple[TripPlan, bool]:
    """Return the plan and whether it came from the cache."""
    raw = f"{start.strip().lower()}|{finish.strip().lower()}"
    key = "trip:" + hashlib.sha256(raw.encode()).hexdigest()
    if (cached := cache.get(key)) is not None:
        return cached, True

    origin, goal = resolve_location(start), resolve_location(finish)
    route = fetch_route(origin.point, goal.point)
    found = stations_along_route(
        route.latitudes,
        route.longitudes,
        route.distance_miles,
        get_station_set(),
        settings.CORRIDOR_MILES,
    )
    bought = plan_fuel_stops(
        [f.route_mile for f in found],
        [f.station.price for f in found],
        route.distance_miles,
        settings.VEHICLE_RANGE_MILES,
        settings.START_WINDOW_MILES,
        settings.STOP_PENALTY_USD * settings.VEHICLE_MPG,
    )
    mpg = settings.VEHICLE_MPG
    plan = TripPlan(
        origin,
        goal,
        route.distance_miles,
        route.duration_hours,
        thin(list(zip(route.latitudes, route.longitudes)), 1500),
        [
            FuelStop(found[i], m / mpg, m / mpg * found[i].station.price)
            for i, m in sorted(bought.items())
        ],
        len(found),
    )
    cache.set(key, plan, settings.TRIP_CACHE_SECONDS)
    return plan, False
