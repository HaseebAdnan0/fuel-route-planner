from django.db import models


class FuelStation(models.Model):
    """A truck stop from the OPIS price list.

    Coordinates are the Census centroid of the station's city, or a
    Nominatim result where Census had no match.
    """

    opis_id = models.PositiveIntegerField(unique=True)
    name = models.CharField(max_length=200)
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=2)
    price = models.FloatField()
    latitude = models.FloatField()
    longitude = models.FloatField()

    def __str__(self) -> str:
        return f"{self.name} ({self.city}, {self.state})"
