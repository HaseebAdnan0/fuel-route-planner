"""Django settings. Every value has a local default; override with env."""

import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


def _env_bool(name: str, default: bool) -> bool:
    return os.environ.get(name, str(default)).lower() in {"1", "true", "yes"}


SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY", "dev-only-insecure-key-change-in-production"
)
DEBUG = _env_bool("DJANGO_DEBUG", True)
ALLOWED_HOSTS = os.environ.get(
    "DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1"
).split(",")

INSTALLED_APPS = [
    "django.contrib.contenttypes",
    "django.contrib.staticfiles",
    "rest_framework",
    "routing",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": []},
    }
]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.environ.get("DJANGO_DB_PATH", str(BASE_DIR / "db.sqlite3")),
    }
}

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "fuel-route",
    }
}

REST_FRAMEWORK = {
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ],
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": [],
    "UNAUTHENTICATED_USER": None,
}

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = False
USE_TZ = True
STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# External APIs
HTTP_USER_AGENT = os.environ.get(
    "HTTP_USER_AGENT", "fuel-route-planner/1.0 (Django assessment)"
)
OSRM_BASE_URL = os.environ.get(
    "OSRM_BASE_URL", "https://router.project-osrm.org"
)
OSRM_TIMEOUT_SECONDS = float(os.environ.get("OSRM_TIMEOUT_SECONDS", "20"))
NOMINATIM_BASE_URL = os.environ.get(
    "NOMINATIM_BASE_URL", "https://nominatim.openstreetmap.org"
)
NOMINATIM_TIMEOUT_SECONDS = float(
    os.environ.get("NOMINATIM_TIMEOUT_SECONDS", "10")
)

# Data files
FUEL_PRICES_CSV_PATH = DATA_DIR / "fuel-prices-for-be-assessment.csv"
STATIONS_CSV_PATH = DATA_DIR / "fuel_stations_geocoded.csv"
PLACES_CSV_PATH = DATA_DIR / "us_places.csv"
SUGGESTIONS_CSV_PATH = DATA_DIR / "place_suggestions.csv"
CENSUS_RAW_DIR = DATA_DIR / "raw"

# Trip planning
VEHICLE_RANGE_MILES = int(os.environ.get("VEHICLE_RANGE_MILES", "500"))
VEHICLE_MPG = float(os.environ.get("VEHICLE_MPG", "10"))
# Stations are placed at their city's centroid, so allow a few miles
# between a station and the route line.
CORRIDOR_MILES = float(os.environ.get("CORRIDOR_MILES", "5"))
# The truck fills up at the cheapest station this close to the start.
START_WINDOW_MILES = float(os.environ.get("START_WINDOW_MILES", "50"))
# Time cost of one stop. Stops the plan from splitting fuel into tiny
# purchases: New York to Los Angeles drops from 21 stops to 7 for $6.56.
STOP_PENALTY_USD = float(os.environ.get("STOP_PENALTY_USD", "5"))
TRIP_CACHE_SECONDS = int(os.environ.get("TRIP_CACHE_SECONDS", "3600"))
