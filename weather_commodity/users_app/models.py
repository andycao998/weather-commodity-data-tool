from django.db import models
from django.contrib.auth.models import AbstractUser

# Create your models here.

class CustomUser(AbstractUser):
    email = models.EmailField(unique=True)
    username = None
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

class SavedSearches(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='saved_searches')
    saved_url = models.TextField()
    saved_timestamp = models.DateTimeField(auto_now_add=True)
    search_year = models.IntegerField()
    search_commodity = models.CharField(max_length=20)

    class Meta:
        ordering = ['-saved_timestamp']

    def __str__(self):
        return self.saved_url
    