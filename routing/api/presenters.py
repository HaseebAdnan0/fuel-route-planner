"""TripPlan to JSON: summary, stops and a GeoJSON map."""

from typing import Any

from routing.services.locations import Location
from routing.services.trip_planner import TripPlan


def plan_to_dict(plan: TripPlan) -> dict[str, Any]:
    """Response body, without request metadata."""
    stops = [
        {
            "stop": n,
            "name": s.place.station.name,
            "address": s.place.station.address,
            "city": s.place.station.city,
            "state": s.place.station.state,
            "price_per_gallon": round(s.place.station.price, 3),
            "route_mile": round(s.place.route_mile, 1),
            "off_route_miles": round(s.place.off_route_miles, 1),
            "gallons": round(s.gallons, 2),
            "cost_usd": round(s.cost, 2),
            "latitude": s.place.station.latitude,
            "longitude": s.place.station.longitude,
        }
        for n, s in enumerate(plan.stops, 1)
    ]
    return {
        "start": _location(plan.start),
        "finish": _location(plan.finish),
        "distance_miles": round(plan.distance_miles, 1),
        "duration_hours": round(plan.duration_hours, 2),
        "total_fuel_cost_usd": round(plan.total_cost, 2),
        "total_gallons": round(plan.total_gallons, 2),
        "stations_in_corridor": plan.stations_in_corridor,
        "fuel_stops": stops,
        "geojson": {
            "type": "FeatureCollection",
            "features": [
                _feature("LineString", [[x, y] for y, x in plan.geometry]),
                *(
                    _feature("Point", [p["longitude"], p["latitude"]], **p)
                    for p in stops
                ),
            ],
        },
    }


def _location(location: Location) -> dict[str, Any]:
    return {
        "query": location.query,
        "label": location.label,
        "latitude": round(location.latitude, 5),
        "longitude": round(location.longitude, 5),
    }


def _feature(
    kind: str, coordinates: list[Any], **props: Any
) -> dict[str, Any]:
    return {
        "type": "Feature",
        "geometry": {"type": kind, "coordinates": coordinates},
        "properties": props,
    }
