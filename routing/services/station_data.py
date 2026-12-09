"""Build the offline data files once: US place table, geocoded stations.

Census Gazetteer centroids cover about 97% of station cities. Nominatim
fills the rest, one call per city, cached on disk so reruns are free.
"""

import csv
import io
import json
import time
import zipfile
from collections.abc import Callable, Iterator
from pathlib import Path

from routing.services.place_names import (
    US_STATES,
    census_keys,
    display_name,
)

CENSUS_FILES = ("2024_Gaz_place_national.zip", "2024_Gaz_cousubs_national.zip")

Point = tuple[float, float]
PlaceTable = dict[tuple[str, str], Point]
STATION_FIELDS = ["opis_id", "name", "address", "city", "state", "price"]


def read_census_places(raw_dir: Path) -> PlaceTable:
    """(state, key) to centroid. Places win over county subdivisions."""
    table: PlaceTable = {}
    for file_name in CENSUS_FILES:
        for state, name, point in _gazetteer_rows(raw_dir / file_name):
            for key in census_keys(name):
                table.setdefault((state, key), point)
    return table


def read_place_suggestions(raw_dir: Path) -> list[list[object]]:
    """[name, state, lat, lng] for each Census place, biggest towns first.

    Incorporated places rank above unincorporated ones (CDPs), then by land
    area, which puts Chicago, IL first for "chi" with no population data.
    """
    ranked: dict[tuple[str, str], tuple[bool, int, list[object]]] = {}
    path = raw_dir / CENSUS_FILES[0]
    for row in _gazetteer_dicts(path):
        name = display_name(row["NAME"])
        state = row["USPS"]
        rank = (row["FUNCSTAT"] == "A", int(row["ALAND"]))
        key = (state, name.lower())
        if key not in ranked or rank > ranked[key][:2]:
            point = [float(row["INTPTLAT"]), float(row["INTPTLONG"])]
            ranked[key] = (*rank, [name, state, *point])
    ordered = sorted(ranked.values(), key=lambda r: (not r[0], -r[1]))
    return [r[2] for r in ordered]


def _gazetteer_rows(path: Path) -> Iterator[tuple[str, str, Point]]:
    for row in _gazetteer_dicts(path):
        point = (float(row["INTPTLAT"]), float(row["INTPTLONG"]))
        yield row["USPS"], row["NAME"], point


def _gazetteer_dicts(path: Path) -> Iterator[dict[str, str]]:
    with zipfile.ZipFile(path) as archive:
        with archive.open(archive.namelist()[0]) as raw:
            text = io.TextIOWrapper(raw, "latin-1")
            head, *rows = csv.reader(text, delimiter="\t")
            head = [h.strip() for h in head]
            for row in rows:
                yield dict(zip(head, (v.strip() for v in row)))


def read_fuel_prices(path: Path) -> list[dict[str, str]]:
    """US rows only, one row per OPIS id, keeping the lowest price."""
    best: dict[str, dict[str, str]] = {}
    with open(path, encoding="utf-8", newline="") as f:
        for raw in csv.DictReader(f):
            row = dict(zip(STATION_FIELDS, _pick(raw)))
            if row["state"] not in US_STATES:
                continue
            kept = best.get(row["opis_id"])
            if kept is None or float(row["price"]) < float(kept["price"]):
                best[row["opis_id"]] = row
    return sorted(best.values(), key=lambda r: int(r["opis_id"]))


def _pick(raw: dict[str, str]) -> list[str]:
    columns = ("OPIS Truckstop ID", "Truckstop Name", "Address", "City")
    values = [raw[c].strip() for c in columns]
    return values + [raw["State"].strip().upper(), raw["Retail Price"]]


def cached_geocoder(
    cache_path: Path, geocode: Callable[[str], Point | None]
) -> Callable[[str], Point | None]:
    """Wrap a geocoder with a JSON file cache and a 1 call/second limit."""
    cache = (
        json.loads(cache_path.read_text("utf-8"))
        if cache_path.exists()
        else {}
    )

    def lookup(query: str) -> Point | None:
        if query not in cache:
            time.sleep(1.1)
            cache[query] = geocode(query)
            cache_path.write_text(json.dumps(cache, indent=1), "utf-8")
        found = cache[query]
        return (found[0], found[1]) if found else None

    return lookup


def write_csv(path: Path, header: list[str], rows: list[list[object]]) -> None:
    """Write rows with a header line."""
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(rows)
