from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.http import JsonResponse
from users_app.models import SavedSearches  
import json
from urllib.parse import urlparse, parse_qs
from django.shortcuts import render
from historical_search_app.models import CommodityPrice
from datetime import date


@login_required
def timeline(request):

    # Get filters from URL
    selected_commodity = request.GET.get("commodity")
    selected_year = request.GET.get("year")

    commodity_data = None

    # Get list of commodities
    commodities = CommodityPrice.objects.values_list(
        "name", flat=True
    ).distinct()

    # Default year
    if not selected_year:
        selected_year = "2013"

    # Get data if commodity selected
    if selected_commodity:

        commodity_data = CommodityPrice.objects.filter(
        name=selected_commodity,
        date__range=[date(int(selected_year), 1, 1), date(int(selected_year), 12, 31)]
    ).order_by("date")

    
    # Frontend fetch data dynamically
    #data = CommodityPrice.objects.filter(
     #   search_commodity=selected_commodity,
      #  search_year=selected_year
    #).order_by("date").values("date", "price")

    #return JsonResponse(list(data), safe=False)

    #delete_search
    #def delete_search(request, id):
     #   search = get_object_or_404(SavedSearches, id=id)
      #  search.delete()
       # return redirect('dashboard_app')

    context = {
        "commodities": commodities,
        "selected_commodity": selected_commodity,
        "selected_year": selected_year,
        "commodity_data": commodity_data,
    }

    return render(request, "timeline.html", context)
    