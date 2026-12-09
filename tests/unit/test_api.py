import numpy as np
import pytest
from django.core.cache import cache

from routing.adapters.osrm import Route
from routing.models import FuelStation
from routing.repository.stations import get_station_set

# A straight route north along longitude -97, about 690 miles.
ROUTE = Route(
    latitudes=np.array([30.0, 40.0]),
    longitudes=np.array([-97.0, -97.0]),
    distance_miles=690.0,
    duration_hours=10.0,
)


@pytest.fixture(name="calls")
def fixture_calls(db, monkeypatch):  # pylint: disable=unused-argument
    cache.clear()
    get_station_set.cache_clear()
    for opis_id, lat, price in [
        (1, 30.05, 3.5),  # near start
        (2, 31.0, 3.0),  # cheaper, mile ~69
        (3, 35.0, 4.0),  # pricey, mile ~345
        (4, 37.0, 2.9),  # cheapest, mile ~483
        (5, 35.0, 1.0),  # cheap but 50 miles off route
    ]:
        lng = -96.0 if opis_id == 5 else -97.0
        FuelStation.objects.create(
            opis_id=opis_id,
            name=f"Stop {opis_id}",
            address="I-35",
            city="Town",
            state="TX",
            price=price,
            latitude=lat,
            longitude=lng,
        )
    calls = []

    def fake_route(start, finish):
        calls.append((start, finish))
        return ROUTE

    monkeypatch.setattr(
        "routing.services.trip_planner.fetch_route", fake_route
    )
    yield calls
    get_station_set.cache_clear()


def test_plans_cheapest_stops_with_one_routing_call(client, calls):
    url = "/api/v1/route/?start=30,-97&finish=40,-97"
    body = client.get(url).json()

    assert [s["name"] for s in body["fuel_stops"]] == [
        "Stop 1",
        "Stop 2",
        "Stop 4",
    ]
    assert body["total_gallons"] == 69.0
    assert body["meta"] == {**body["meta"], "routing_api_calls": 1}
    assert body["map_url"].startswith("http://testserver/api/v1/route/map/")
    assert len(calls) == 1

    again = client.post(
        "/api/v1/route/",
        {"start": "30,-97", "finish": "40,-97"},
        "application/json",
    ).json()
    assert again["meta"]["cached"] is True
    assert len(calls) == 1


def test_map_page_renders_from_cache(client, calls):
    client.get("/api/v1/route/?start=30,-97&finish=40,-97")
    page = client.get("/api/v1/route/map/?start=30,-97&finish=40,-97")
    assert page.status_code == 200
    assert b"Stop 4" in page.content
    assert len(calls) == 1


@pytest.mark.parametrize(
    "query, status",
    [
        ("start=30,-97", 400),  # missing finish
        ("start=51.5,-0.12&finish=40,-97", 400),  # London
        ("start=Toronto, ON&finish=40,-97", 400),  # not a US state
    ],
)
def test_bad_input(client, calls, query, status):
    assert client.get(f"/api/v1/route/?{query}").status_code == status
    assert not calls
