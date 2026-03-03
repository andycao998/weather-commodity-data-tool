from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from searches_app.models import SavedSearches  
import json


@login_required
def saved_searches(request):
    user = request.user
    searches = SavedSearch.objects.filter(user=user)

    # Filters
    selected_commodity = request.GET.get('commodity', '')
    selected_year = request.GET.get('year', '')

    if selected_commodity:
        searches = searches.filter(commodity=selected_commodity)
    if selected_year:
        searches = searches.filter(year=selected_year)

    # Get distinct filter options
    commodities = searches.values_list('commodity', flat=True).distinct()
    years = searches.values_list('year', flat=True).distinct()

    context = {
        'searches': searches,
        'commodities': commodities,
        'years': years,
        'selected_commodity': selected_commodity,
        'selected_year': selected_year,
        'APPNAME': "CropCast",  
    }
    return render(request, 'dashboard/dashboard.html', context)

@login_required
def delete_search(request, id):
    if request.method == 'POST':
        search = get_object_or_404(SavedSearch, pk=id, user=request.user)
        search.delete()
    return redirect('dashboard')


@login_required
def data_page(request, id):
    search = get_object_or_404(SavedSearch, pk=id, user=request.user)
    # You can pass saved charts or data to template
    context = {'search': search}
    return render(request, 'dashboard/data_page.html', context)

@login_required
def search_page(request):
    # Implement search form logic here
    return render(request, 'dashboard/search.html')

@login_required
def landing_page(request):
    return render(request, 'dashboard/landing.html')