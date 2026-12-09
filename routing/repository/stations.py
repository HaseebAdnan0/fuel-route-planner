"""Keep all ~6,600 stations in memory as numpy arrays after first use."""

from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from routing.models import FuelStation
from routing.services.geo import FloatArray, to_unit_vectors


@dataclass(frozen=True)
class StationSet:
    """Stations plus their coordinates as arrays."""

    stations: list[FuelStation]
    latitudes: FloatArray
    longitudes: FloatArray
    vectors: FloatArray


def build_station_set(stations: list[FuelStation]) -> StationSet:
    """Array view of a station list."""
    lats = np.array([s.latitude for s in stations], dtype=np.float64)
    lngs = np.array([s.longitude for s in stations], dtype=np.float64)
    return StationSet(stations, lats, lngs, to_unit_vectors(lats, lngs))


@lru_cache(maxsize=1)
def get_station_set() -> StationSet:
    """All stations, read from the DB once per process."""
    return build_station_set(list(FuelStation.objects.all()))
