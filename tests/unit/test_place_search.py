import pytest

from routing.services.locations import resolve_location
from routing.services.place_search import load_suggestions, suggest_places


def labels(query, limit=3):
    return [p.label for p in suggest_places(query, limit)]


@pytest.mark.parametrize(
    "query, first",
    [
        ("chi", "Chicago, IL"),
        ("los", "Los Angeles, CA"),
        ("hou", "Houston, TX"),
        ("saint lou", "St. Louis, MO"),
        ("st. l", "St. Louis, MO"),
        ("fort w", "Fort Worth, TX"),
        ("springfield, ma", "Springfield, MA"),
    ],
)
def test_biggest_match_comes_first(query, first):
    assert labels(query)[0] == first


def test_state_filter_and_later_words():
    assert all(
        label.endswith(", MO") for label in labels("springfield, mo", 8)
    )
    assert "North Las Vegas, NV" in labels("vegas", 8)


@pytest.mark.parametrize("query", ["c", "", "  ", "chicago, ZZ", "chi, ill"])
def test_too_short_or_bad_state_gives_nothing(query):
    assert not suggest_places(query)


def test_every_suggestion_resolves_without_an_api_call(monkeypatch):
    def no_geocoder(text):
        raise AssertionError(f"geocoder called for {text}")

    monkeypatch.setattr("routing.services.locations.geocode_us", no_geocoder)
    places = [place for _, place in load_suggestions()]
    assert len(places) > 30_000
    for place in places:
        resolve_location(place.label)


def test_places_endpoint(client):
    body = client.get("/api/v1/places/", {"q": "denv", "limit": 2}).json()
    assert body["results"][0]["label"] == "Denver, CO"
    assert len(body["results"]) == 2
    assert client.get("/api/v1/places/").status_code == 400
    assert client.get("/api/v1/places/", {"q": "x" * 101}).status_code == 400
