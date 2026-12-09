from django.urls import path

from routing.api.views import PlaceSuggestView, RoutePlanView

urlpatterns = [
    path("route/", RoutePlanView.as_view(), name="route-plan"),
    path("places/", PlaceSuggestView.as_view(), name="place-suggest"),
]
