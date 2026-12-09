import csv
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandParser
from django.db import transaction

from routing.adapters.nominatim import geocode_us
from routing.models import FuelStation
from routing.repository.stations import get_station_set
from routing.services import station_data as data
from routing.services.locations import (
    LocationError,
    load_places,
    resolve_location,
)
from routing.services.place_names import find_place


def _resolves(label: str) -> bool:
    """True when the planner accepts this "City, ST" offline."""
    try:
        resolve_location(label)
    except LocationError:
        return False
    return True


class Command(BaseCommand):
    """Load geocoded stations into the DB, rebuilding the files if asked."""

    help = "Load fuel stations. --rebuild regenerates the geocoded CSVs."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument("--rebuild", action="store_true")

    def handle(self, *args: Any, **options: Any) -> None:
        if options["rebuild"]:
            self._rebuild()
        with open(settings.STATIONS_CSV_PATH, encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        with transaction.atomic():
            FuelStation.objects.all().delete()
            FuelStation.objects.bulk_create(FuelStation(**row) for row in rows)
        get_station_set.cache_clear()
        self.stdout.write(f"Loaded {len(rows)} stations.")

    def _rebuild(self) -> None:
        places = data.read_census_places(settings.CENSUS_RAW_DIR)
        data.write_csv(
            settings.PLACES_CSV_PATH,
            ["state", "key", "lat", "lng"],
            [[s, k, *p] for (s, k), p in sorted(places.items())],
        )
        load_places.cache_clear()
        data.write_csv(
            settings.SUGGESTIONS_CSV_PATH,
            ["name", "state", "lat", "lng"],
            [
                row
                for row in data.read_place_suggestions(settings.CENSUS_RAW_DIR)
                if find_place(places, str(row[0]), str(row[1]))
                and _resolves(f"{row[0]}, {row[1]}")
            ],
        )
        fallback = data.cached_geocoder(
            settings.DATA_DIR / "nominatim_cache.json",
            lambda q: (
                (r.latitude, r.longitude) if (r := geocode_us(q)) else None
            ),
        )
        located = []
        for row in data.read_fuel_prices(settings.FUEL_PRICES_CSV_PATH):
            point = find_place(places, row["city"], row["state"]) or fallback(
                f"{row['city']}, {row['state']}, USA"
            )
            if point:
                located.append([*row.values(), *point])
            else:
                self.stderr.write(f"Skipped {row['city']}, {row['state']}")
        data.write_csv(
            settings.STATIONS_CSV_PATH,
            [*data.STATION_FIELDS, "latitude", "longitude"],
            located,
        )
        self.stdout.write(f"Geocoded {len(located)} stations.")
