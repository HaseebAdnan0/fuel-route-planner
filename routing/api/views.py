import time
from typing import Any
from urllib.parse import urlencode

from django.urls import reverse
from rest_framework import serializers
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from routing.adapters.nominatim import GeocodingError
from routing.adapters.osrm import RoutingError
from routing.api.presenters import plan_to_dict
from routing.services.fuel_optimizer import NoFeasiblePlanError
from routing.services.locations import LocationError
from routing.services.place_search import suggest_places
from routing.services.trip_planner import plan_trip

ERROR_STATUS: dict[type[Exception], int] = {
    LocationError: 400,
    NoFeasiblePlanError: 422,
    GeocodingError: 502,
    RoutingError: 502,
}
PLAN_ERRORS = (
    LocationError,
    NoFeasiblePlanError,
    GeocodingError,
    RoutingError,
)


class RouteQuery(serializers.Serializer[Any]):
    """Each value is "City, ST", "lat,lng" or a US address."""

    start = serializers.CharField(max_length=200)
    finish = serializers.CharField(max_length=200)


class RoutePlanView(APIView):
    """GET ?start=&finish= or POST {"start", "finish"}."""

    def get(self, request: Request) -> Response:
        """Plan from the query string."""
        return self.plan(request, request.query_params)

    def post(self, request: Request) -> Response:
        """Plan from the JSON body."""
        return self.plan(request, request.data)

    def plan(self, request: Request, data: Any) -> Response:
        """Validate, plan, and add timing metadata."""
        started = time.perf_counter()
        query = RouteQuery(data=data)
        query.is_valid(raise_exception=True)
        try:
            plan, cached = plan_trip(**query.validated_data)
        except PLAN_ERRORS as exc:
            return Response({"error": str(exc)}, ERROR_STATUS[type(exc)])
        body = plan_to_dict(plan)
        body["map_url"] = request.build_absolute_uri(
            f"{reverse('home')}?{urlencode(query.validated_data)}"
        )
        body["meta"] = {
            "cached": cached,
            "routing_api_calls": 0 if cached else 1,
            "elapsed_ms": round((time.perf_counter() - started) * 1000),
        }
        return Response(body)


class PlaceQuery(serializers.Serializer[Any]):
    """What someone has typed so far, and how many suggestions to return."""

    q = serializers.CharField(max_length=100, trim_whitespace=False)
    limit = serializers.IntegerField(min_value=1, max_value=20, default=8)


class PlaceSuggestView(APIView):
    """GET ?q=chi gives US places to pick from. Local table, no API call."""

    def get(self, request: Request) -> Response:
        """Suggestions, biggest places first."""
        query = PlaceQuery(data=request.query_params)
        query.is_valid(raise_exception=True)
        places = suggest_places(
            query.validated_data["q"].lower(), query.validated_data["limit"]
        )
        results = [
            {
                "label": p.label,
                "latitude": p.latitude,
                "longitude": p.longitude,
            }
            for p in places
        ]
        response = Response({"results": results})
        response["Cache-Control"] = "public, max-age=86400"
        return response
