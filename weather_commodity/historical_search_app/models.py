from django.db import models
from django.db.models import UniqueConstraint

# Create your models here.
class DailyWeather(models.Model):
    station_id = models.CharField(max_length=50)
    date = models.DateField()
    tmax = models.FloatField(null=True, blank=True)
    tmin = models.FloatField(null=True, blank=True)
    prcp = models.FloatField(null=True, blank=True)
    awnd = models.FloatField(null=True, blank=True)
    snow = models.FloatField(null=True, blank=True)

    class Meta:
        constraints = [
            UniqueConstraint(fields=['station_id', 'date'], name='unique_station_date')
        ]

class DailyCommodity(models.Model):
    cmd_ticker = models.CharField(max_length=50)
    date = models.DateField()
    open = models.FloatField(null=True, blank=True)
    high = models.FloatField(null=True, blank=True)
    low = models.FloatField(null=True, blank=True)
    close = models.FloatField(null=True, blank=True)
    volume = models.FloatField(null=True, blank=True)

    class Meta:
        constraints = [UniqueConstraint(fields=['cmd_ticker', 'date'], name='unique_cmd_date')
]