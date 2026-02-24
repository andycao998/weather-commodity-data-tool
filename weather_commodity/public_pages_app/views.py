from django.shortcuts import render
from users_app.models import SavedSearches

# Create your views here.
def landing(request):
    if request.user.is_authenticated:
        saved_searches = SavedSearches.objects.filter(user=request.user)
        context = {
           'saved_searches': saved_searches 
        }

        return render(request, 'public/landing.html', context)
    else:
        return render(request, 'public/landing.html')