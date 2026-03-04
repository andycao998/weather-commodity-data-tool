from django.shortcuts import render
from users_app.models import SavedSearches

# Create your views here.
def landing(request):
    return render(request, 'public/landing.html')