"""Find stations near a route and place each at its route mile."""

from dataclasses import dataclass

import numpy as np
from scipy.spatial import cKDTree

from routing.models import FuelStation
from routing.repository.stations import StationSet
from routing.services import geo


@dataclass(frozen=True)
class RouteStation:
    """A station inside the corridor."""

    station: FuelStation
    route_mile: float
    off_route_miles: float


def stations_along_route(
    lats: geo.FloatArray,
    lngs: geo.FloatArray,
    total_miles: float,
    station_set: StationSet,
    corridor_miles: float,
) -> list[RouteStation]:
    """Stations within corridor_miles of the route, by route mile.

    Geometry miles get scaled to the router's distance so station miles
    agree with the trip length.
    """
    lats, lngs = geo.densify(lats, lngs, max_step_miles=1.0)
    miles = np.concatenate(([0.0], np.cumsum(geo.segment_miles(lats, lngs))))
    miles *= total_miles / max(miles[-1], 1e-9)

    pad = corridor_miles / 69 + 0.1  # degrees; 1 degree latitude ~ 69 mi
    candidates = np.flatnonzero(
        (station_set.latitudes > lats.min() - pad)
        & (station_set.latitudes < lats.max() + pad)
        & (station_set.longitudes > lngs.min() - 2 * pad)
        & (station_set.longitudes < lngs.max() + 2 * pad)
    )
    tree = cKDTree(geo.to_unit_vectors(lats, lngs))
    chords, nearest = tree.query(station_set.vectors[candidates])
    found = [
        RouteStation(station_set.stations[i], float(miles[p]), float(d))
        for i, p, d in zip(candidates, nearest, geo.chord_to_miles(chords))
        if d <= corridor_miles
    ]
    return sorted(found, key=lambda rs: (rs.route_mile, rs.station.price))
