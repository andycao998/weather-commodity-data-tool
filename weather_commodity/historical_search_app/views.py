from django.shortcuts import render
from django.db.models import F, FloatField, ExpressionWrapper
from historical_search_app.models import DailyWeather, DailyCommodity


def search(request):
    return render(request, 'search/search.html')


def data(request):
    station = request.GET.get('station')
    station_name = request.GET.get('station_name', station)
    temp = request.GET.get('temp')
    temp_unit = request.GET.get('temp_unit')
    precip = request.GET.get('precip')
    precip_unit = request.GET.get('precip_unit')
    cmd_ticker = request.GET.get('cmd_ticker', 'corn')

    target_temperature = convert_temp(float(temp), temp_unit)
    target_precipitation = convert_precipitation(float(precip), precip_unit)

    temperature_tolerance = 1.39
    precipipation_tolerance = 2.5

    results_data, summary = get_data(
        station_id=station,
        target_temperature=target_temperature,
        target_precipitation=target_precipitation,
        cmd_ticker=cmd_ticker
    )

    context = {
        'station': station,
        'station_name': station_name,
        'temp': temp,
        'temp_unit': temp_unit,
        'precip': precip,
        'precip_unit': precip_unit,
        'cmd_ticker': cmd_ticker,
        'target_temperature': round(target_temperature, 2),
        'target_precipitation': round(target_precipitation, 2),
        'temperature_tolerance': temperature_tolerance,
        'precipipation_tolerance': precipipation_tolerance,
        'results': results_data,
        'summary': summary,
    }
    return render(request, 'search/data.html', context)

def convert_temp(value, unit):
    if unit == 'F':
        return (value - 32) * 5 / 9
    return value

def convert_precipitation(value, unit):
    if unit == 'in':
        return value * 25.4
    return value

def get_data(station_id, target_temperature, target_precipitation, cmd_ticker='corn'):
    precipipation_tolerance=2.5
    temperature_tolerance=1.39

    weather_query_data = (DailyWeather.objects
        .filter(station_id=station_id, tmax__isnull=False,tmin__isnull=False,)
        .annotate(avg_temp=ExpressionWrapper((F('tmax') + F('tmin')) / 2.0, output_field=FloatField()))
        .filter(avg_temp__gte=target_temperature - temperature_tolerance, avg_temp__lte=target_temperature + temperature_tolerance,)
    )

    weather_query_data = weather_query_data.filter(
        prcp__isnull=False,
        prcp__gte=max(target_precipitation - precipipation_tolerance, 0),
        prcp__lte=target_precipitation + precipipation_tolerance,
    )

    weather_query_data = weather_query_data.order_by('date')
    
    weather_data_rows = list(weather_query_data.values('date', 'tmax', 'tmin', 'prcp', 'awnd', 'snow', 'avg_temp'))

    matching_dates = [row['date'] for row in weather_data_rows]
    corn_qs = DailyCommodity.objects.filter(
        cmd_ticker=cmd_ticker,
        date__in=matching_dates
    )
    corn_by_date = {row.date: row for row in corn_qs}

    results = []
    for weather_row in weather_data_rows:
        corn = corn_by_date.get(weather_row['date'])
        results.append({
            'date': weather_row['date'],
            'avg_temp': round(weather_row['avg_temp'], 2),
            'tmax': weather_row['tmax'],
            'tmin': weather_row['tmin'],
            'prcp': weather_row['prcp'],
            'awnd': weather_row['awnd'],
            'snow': weather_row['snow'],
            'corn_open': corn.open if corn else None,
            'corn_high': corn.high if corn else None,
            'corn_low': corn.low if corn else None,
            'corn_close': corn.close if corn else None,
            'corn_volume': corn.volume if corn else None,
        })

    combined_data = {
        'total_weather_matches': len(results),
        'with_corn_data': sum(1 for row in results if row['corn_close'] is not None),
    }

    return results, combined_data