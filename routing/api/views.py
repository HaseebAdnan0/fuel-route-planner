import time
from typing import Any
from urllib.parse import urlencode

from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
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
            f"{reverse('route-map')}?{urlencode(query.validated_data)}"
        )
        body["meta"] = {
            "cached": cached,
            "routing_api_calls": 0 if cached else 1,
            "elapsed_ms": round((time.perf_counter() - started) * 1000),
        }
        return Response(body)


def route_map(request: HttpRequest) -> HttpResponse:
    """Leaflet map of a trip. Reuses the cached plan, so no API call."""
    query = RouteQuery(data=request.GET)
    if not query.is_valid():
        return HttpResponse("Pass start and finish.", status=400)
    try:
        plan, _ = plan_trip(**query.validated_data)
    except PLAN_ERRORS as exc:
        return HttpResponse(str(exc), status=ERROR_STATUS[type(exc)])
    return render(request, "routing/map.html", {"trip": plan_to_dict(plan)})
