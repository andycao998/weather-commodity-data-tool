from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from users_app.models import SavedSearches  
import json
from urllib.parse import urlparse, parse_qs

@login_required
def dashboard(request):
    user_id = request.user
    searches = SavedSearches.objects.filter(user_id=user_id)
    years = searches.values_list('search_year', flat=True).distinct().order_by()
    commodities = searches.values_list('search_commodity', flat=True).distinct().order_by()
    selected_commodity = request.GET.get('commodity', '')
    selected_year = request.GET.get('year', '')

    if selected_commodity:
        searches = searches.filter(search_commodity=selected_commodity)
    if selected_year:
        searches = searches.filter(search_year=selected_year)

    context = {
        'searches': searches,
        'years': years,
        'commodities': commodities,
        'selected_commodity': selected_commodity,
        'selected_year': selected_year,
    }

    return render(request, 'dashboard/dashboard.html', context)

@login_required
def delete_search(request, id):
    if request.method == 'POST':
        search = get_object_or_404(SavedSearches, pk=id, user=request.user)
        search.delete()
    return redirect('dashboard')
