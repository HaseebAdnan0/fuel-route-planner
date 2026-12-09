"""Client for the OSRM routing API (free public demo server by default).

One request per trip: OSRM returns distance, duration and the full
geometry together.
"""

from dataclasses import dataclass

import numpy as np
import requests
from django.conf import settings

from routing.services.geo import FloatArray, decode_polyline

_METERS_PER_MILE = 1609.344


class RoutingError(Exception):
    """Raised when the routing API fails or finds no route."""


@dataclass(frozen=True)
class Route:
    """A driving route between two points."""

    latitudes: FloatArray
    longitudes: FloatArray
    distance_miles: float
    duration_hours: float


def fetch_route(
    start: tuple[float, float], finish: tuple[float, float]
) -> Route:
    """Return the driving route from start to finish, as (lat, lng)."""
    coordinates = f"{start[1]},{start[0]};{finish[1]},{finish[0]}"
    url = f"{settings.OSRM_BASE_URL}/route/v1/driving/{coordinates}"
    try:
        response = requests.get(
            url,
            params={"overview": "full", "geometries": "polyline"},
            headers={"User-Agent": settings.HTTP_USER_AGENT},
            timeout=settings.OSRM_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, ValueError) as exc:
        raise RoutingError(f"Routing API request failed: {exc}") from exc

    if payload.get("code") != "Ok" or not payload.get("routes"):
        raise RoutingError(
            f"Routing API found no route: {payload.get('code', 'unknown')}"
        )

    best = payload["routes"][0]
    points = decode_polyline(best["geometry"])
    return Route(
        latitudes=np.array([p[0] for p in points], dtype=np.float64),
        longitudes=np.array([p[1] for p in points], dtype=np.float64),
        distance_miles=best["distance"] / _METERS_PER_MILE,
        duration_hours=best["duration"] / 3600,
    )
