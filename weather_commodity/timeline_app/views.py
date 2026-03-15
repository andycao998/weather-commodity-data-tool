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
import pandas as pd

@login_required
def timeline(request):
    # Get filters from URL
    selected_commodity = request.GET.get('commodity', 'wheat')
    # selected_year = request.GET.get("year")
    start_year = request.GET.get('year_min', '2000')
    end_year = request.GET.get('year_max', '2025')

    commodity_data = None

    # Get list of commodities
    commodities = CommodityPrice.objects.values_list(
        "name", flat=True
    ).distinct()

    # Get data if commodity selected
    commodity_data = CommodityPrice.objects.filter(
        name=selected_commodity.title(),
        date__range=[date(int(start_year), 1, 1), date(int(end_year), 12, 31)]
    ).values('date', 'close')

    commodity_df = pd.DataFrame.from_records(commodity_data)
    commodity_df['date'] = pd.to_datetime(commodity_df['date'])
    commodity_df = commodity_df.set_index('date')
    commodity_df = commodity_df.resample('W').agg({
        'close': 'last',
    })
    commodity_df = commodity_df.round(2)
    commodity_df = commodity_df.bfill()

    context = {
        'commodities': commodities,
        'selected_commodity': selected_commodity,
        'title': json.dumps(f'{selected_commodity.title()} Closing Price'),
        'labels': json.dumps(commodity_df.index.strftime('%Y-%m-%d').tolist()),
        'close': commodity_df['close'].tolist(),
        'selected_years': json.dumps(f'{start_year}-{end_year}'),
    }

    return render(request, "timeline.html", context)
    