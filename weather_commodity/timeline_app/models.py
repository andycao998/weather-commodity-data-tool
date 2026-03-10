from django.db import models

# Create your models here.

class CommodityPrice(models.Model):
    commodity = models.CharField(max_length=100)
    date = models.DateField()
    year = models.IntegerField()
    price = models.FloatField()

    def __str__(self):
        return f"{self.commodity} - {self.date}"

