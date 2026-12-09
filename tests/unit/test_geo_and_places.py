import numpy as np

from routing.services import geo
from routing.services.place_names import (
    census_keys,
    display_name,
    query_keys,
)


def test_decode_polyline_google_example():
    points = geo.decode_polyline("_p~iF~ps|U_ulLnnqC_mqNvxq`@")
    assert points == [(38.5, -120.2), (40.7, -120.95), (43.252, -126.453)]


def test_densify_caps_step_and_keeps_ends():
    lats, lngs = np.array([30.0, 31.0]), np.array([-97.0, -97.0])
    new_lats, new_lngs = geo.densify(lats, lngs, max_step_miles=1.0)
    assert geo.segment_miles(new_lats, new_lngs).max() <= 1.0
    assert (new_lats[0], new_lats[-1]) == (30.0, 31.0)
    assert round(geo.segment_miles(lats, lngs)[0]) == 69


def test_thin_keeps_last_point():
    points = [(float(i), 0.0) for i in range(10)]
    assert geo.thin(points, 4) == [points[0], points[3], points[6], points[9]]
    assert geo.thin(points, 20) == points


def test_place_keys_match_census_and_csv_names():
    assert census_keys("Oklahoma City city") == ["oklahoma city"]
    assert (
        census_keys("Nashville-Davidson metropolitan government (balance)")[-1]
        == "nashville"
    )
    assert "ft worth" in query_keys("Fort Worth")
    assert query_keys("Mc Calla") == census_keys("McCalla city")


def test_display_name_drops_census_suffixes():
    assert display_name("Chicago city") == "Chicago"
    assert display_name("St. Louis city") == "St. Louis"
    assert (
        display_name("Lynchburg, Moore County metropolitan government")
        == "Lynchburg"
    )
    assert display_name("Boise City city") == "Boise City"
