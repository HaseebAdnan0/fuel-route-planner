"""Geometry helpers on a spherical earth."""

from typing import TypeAlias

import numpy as np
from numpy.typing import NDArray

EARTH_RADIUS_MILES = 3958.8
FloatArray: TypeAlias = NDArray[np.float64]


def decode_polyline(encoded: str) -> list[tuple[float, float]]:
    """Decode a Google encoded polyline (precision 5) to (lat, lng)."""
    points: list[tuple[float, float]] = []
    index, coords = 0, [0, 0]
    while index < len(encoded):
        for axis in (0, 1):
            shift = result = 0
            while True:
                byte = ord(encoded[index]) - 63
                index += 1
                result |= (byte & 0x1F) << shift
                shift += 5
                if byte < 0x20:
                    break
            coords[axis] += ~(result >> 1) if result & 1 else result >> 1
        points.append((coords[0] / 1e5, coords[1] / 1e5))
    return points


def to_unit_vectors(lats: FloatArray, lngs: FloatArray) -> FloatArray:
    """Lat/lng degrees to 3D unit vectors, shape (n, 3)."""
    phi, lam = np.radians(lats), np.radians(lngs)
    return np.column_stack(
        (np.cos(phi) * np.cos(lam), np.cos(phi) * np.sin(lam), np.sin(phi))
    )


def chord_to_miles(chord: FloatArray) -> FloatArray:
    """Unit sphere chord length to great circle miles."""
    return 2 * EARTH_RADIUS_MILES * np.arcsin(np.clip(chord / 2, 0, 1))


def segment_miles(lats: FloatArray, lngs: FloatArray) -> FloatArray:
    """Length in miles of each segment between consecutive points."""
    steps = np.diff(to_unit_vectors(lats, lngs), axis=0)
    return chord_to_miles(np.linalg.norm(steps, axis=1))


def densify(
    lats: FloatArray, lngs: FloatArray, max_step_miles: float
) -> tuple[FloatArray, FloatArray]:
    """Insert points so no segment is longer than max_step_miles."""
    pieces = np.maximum(
        np.ceil(segment_miles(lats, lngs) / max_step_miles), 1
    ).astype(int)
    start = np.repeat(np.arange(len(pieces)), pieces)
    frac = np.concatenate([np.arange(n) / n for n in pieces] + [[0.0]])
    start = np.append(start, len(lats) - 1)
    end = np.minimum(start + 1, len(lats) - 1)
    return (
        lats[start] + (lats[end] - lats[start]) * frac,
        lngs[start] + (lngs[end] - lngs[start]) * frac,
    )


def thin(
    points: list[tuple[float, float]], max_points: int
) -> list[tuple[float, float]]:
    """Keep every nth point (and the last) to cap the list size."""
    step = -(-len(points) // max_points)
    return points[::step] + ([points[-1]] if (len(points) - 1) % step else [])
