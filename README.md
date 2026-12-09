# Fuel Route Planner

Django 6.1 + DRF API. Give it a start and finish in the USA; it returns the route, a map, the cheapest fuel stops for a truck with a 500 mile range, and the total fuel cost at 10 mpg.

**Live demo:** https://fuel.haseebadnan.com (planner and map) · API: [`/api/v1/route/?start=Dallas, TX&finish=Denver, CO`](https://fuel.haseebadnan.com/api/v1/route/?start=Dallas,%20TX&finish=Denver,%20CO)

## Run

```sh
python -m venv .venv && source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py load_stations     # loads data/fuel_stations_geocoded.csv
python manage.py runserver
```

## API

`GET /api/v1/route/?start=Dallas, TX&finish=Denver, CO`, or `POST /api/v1/route/` with `{"start": "...", "finish": "..."}`. Each location takes `"City, ST"`, `"lat,lng"` or a US address.

```json
{
  "start": {"query": "Dallas, TX", "label": "Dallas, TX", "latitude": 32.79333, "longitude": -96.76651},
  "finish": {"query": "Denver, CO", "label": "Denver, CO", "latitude": 39.76185, "longitude": -104.88111},
  "distance_miles": 779.4,
  "duration_hours": 14.48,
  "total_fuel_cost_usd": 214.08,
  "total_gallons": 77.9,
  "stations_in_corridor": 98,
  "fuel_stops": [
    {"stop": 1, "name": "RaceTrac #2626", "address": "I-20 Exit 472", "city": "Dallas", "state": "TX",
     "price_per_gallon": 2.864, "route_mile": 0.0, "off_route_miles": 0.0, "gallons": 17.6, "cost_usd": 50.41,
     "latitude": 32.793333, "longitude": -96.766513},
    {"stop": 2, "name": "7-ELEVEN #218", "city": "Harrold", "route_mile": 176.2, "gallons": 50.0, "...": "..."},
    {"stop": 3, "name": "QUIKTRIP #7914", "city": "Amarillo", "route_mile": 368.5, "gallons": 10.3, "...": "..."}
  ],
  "geojson": {"type": "FeatureCollection", "features": ["route LineString", "a Point per stop"]},
  "map_url": "http://localhost:8000/?start=Dallas%2C+TX&finish=Denver%2C+CO",
  "meta": {"cached": false, "routing_api_calls": 1, "elapsed_ms": 996}
}
```

`map_url` opens the planner page at `/` for that trip: a Leaflet map with the route and numbered stops, the cost breakdown, and a form for new trips. The page calls this same API, so a repeat trip comes from cache with no routing call.

`GET /api/v1/places/?q=chi` suggests US places while someone types (`Chicago, IL` first), for the planner's start and finish boxes. It searches 31,825 Census places in memory, biggest towns first, with no API call, and every suggestion resolves offline when planned.

## How it works

1. **Locations.** `"lat,lng"` and `"City, ST"` resolve offline from US Census Gazetteer centroids. Other text falls back to one Nominatim call.
2. **Route.** One OSRM call returns distance, duration and full geometry.
3. **Corridor.** The route gets densified to 1 mile steps and put in a KD-tree. Stations within 5 miles of the line become candidates, each placed at its route mile.
4. **Fuel stops.** Dynamic programming over (station, fuel in tank), one numpy pass per station, about 20 ms. It minimizes fuel cost plus a $5 cost per stop, so the plan avoids tiny top-ups: New York to Los Angeles drops from 21 stops to 7 for $6.56 more fuel. `tests/unit/test_fuel_optimizer.py` checks the zero-penalty result against a brute-force search on 200 random trips.
5. **Cache.** Plans get cached for an hour per start/finish pair. A repeat request makes zero API calls and returns in under 10 ms.

| Trip | Miles | Stops | Fuel cost | First request |
| --- | --- | --- | --- | --- |
| Dallas, TX to Denver, CO | 779 | 3 | $214.08 | 1.0 s |
| New York, NY to Los Angeles, CA | 2,811 | 7 | $865.56 | 2.0 s |
| Seattle, WA to Miami, FL | 3,303 | 9 | $1,034.64 | 2.4 s |

Most of the first request time is the OSRM call.

## Assumptions

- The truck starts empty. Its first stop lies within 50 miles of the start, and the miles driven to it get billed at its price, so the total covers every mile of the trip.
- The CSV has no coordinates. Each station sits at its city's Census centroid (97% of rows), or a Nominatim result for the rest. `load_stations --rebuild` regenerates `data/*.csv` from the raw CSV and the Census zips in `data/raw/`.
- US rows only; Canadian stations get dropped. Duplicate OPIS ids keep the lowest price.
- Detour miles to a station are not added to the fuel bill.

## Settings

Env vars with defaults: `VEHICLE_RANGE_MILES=500`, `VEHICLE_MPG=10`, `CORRIDOR_MILES=5`, `START_WINDOW_MILES=50`, `STOP_PENALTY_USD=5`, `OSRM_BASE_URL`, `NOMINATIM_BASE_URL`.

## Quality

```sh
make lint    # black, isort, flake8, mypy (strict), pylint >= 9.99
make tests   # pytest with coverage
```
