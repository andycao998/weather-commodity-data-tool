from django.shortcuts import render
from django.db.models import F, FloatField, ExpressionWrapper
from historical_search_app.models import DailyWeather, CommodityPrice
from datetime import date
import meteostat as ms
import pandas as pd

def search(request):
    return render(request, 'search/search.html')


def data(request):
    station = request.GET.get('station')
    station_name = request.GET.get('station_name', station)
    temp = request.GET.get('temp')
    temp_unit = request.GET.get('temp_unit')
    precip = request.GET.get('precip')
    precip_unit = request.GET.get('precip_unit')
    cmd_ticker = request.GET.get('cmd_ticker', 'ZC=F')
    cmd_name = request.GET.get('cmd_name', 'Corn')

    target_temperature = convert_temp(float(temp), temp_unit)
    target_precipitation = convert_precipitation(float(precip), precip_unit)

    temperature_tolerance = 1.39
    precipitation_tolerance = 2.5

    results_data, summary = get_data(
        station_id=station,
        target_temperature=target_temperature,
        temp_unit=temp_unit,
        target_precipitation=target_precipitation,
        precip_unit=precip_unit,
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
        'cmd_name': cmd_name,
        'target_temperature': round(target_temperature, 2),
        'target_precipitation': round(target_precipitation, 2),
        'temperature_tolerance': temperature_tolerance,
        'precipitation_tolerance': precipitation_tolerance,
        'results': results_data,
        'summary': summary,
    }
    return render(request, 'search/data.html', context)

def convert_temp(value, unit):
    if unit == '°F':
        return (value - 32) * 5 / 9
    return value

def reconvert_temp(value, unit):
    if unit == '°F':
        return (value * 1.8) + 32
    return value

def convert_precipitation(value, unit):
    if unit == 'in':
        return value * 25.4
    return value

def reconvert_precipitation(value, unit):
    if unit == 'in':
        return value / 25.4
    return value

def get_data(station_id, target_temperature, temp_unit, target_precipitation, precip_unit, cmd_ticker='ZC=F'):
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
    commodity_qs = CommodityPrice.objects.filter(
        symbol=cmd_ticker,
        date__in=matching_dates
    )
    commodity_by_date = {row.date: row for row in commodity_qs}

    results = []
    for weather_row in weather_data_rows:
        commodity = commodity_by_date.get(weather_row['date'])
        results.append({
            'date': weather_row['date'],
            'avg_temp': round(reconvert_temp(weather_row['avg_temp'], temp_unit), 2),
            'tmax': round(reconvert_temp(weather_row['tmax'], temp_unit), 2),
            'tmin': round(reconvert_temp(weather_row['tmin'], temp_unit), 2),
            'prcp': round(reconvert_precipitation(weather_row['prcp'], precip_unit), 2),
            'awnd': weather_row['awnd'],
            'snow': round(reconvert_precipitation(weather_row['snow'], precip_unit), 2),
            'commodity_open': commodity.open if commodity else None,
            'commodity_high': commodity.high if commodity else None,
            'commodity_low': commodity.low if commodity else None,
            'commodity_close': commodity.close if commodity else None,
            'commodity_volume': commodity.volume if commodity else None,
        })

    combined_data = {
        'total_weather_matches': len(results),
        'with_commodity_data': sum(1 for row in results if row['commodity_close'] is not None),
    }

    return results, combined_data

def fetch_data(request):
    year = int(request.GET.get('year'))
    lat = float(request.GET.get('lat'))
    long = float(request.GET.get('long'))
    name = request.GET.get('commodity')

    location = ms.Point(lat, long)
    start = date(year, 1, 1)
    end = date(year, 12, 31)

    stations = ms.stations.nearby(location, limit=3)

    # ts = ms.daily(stations, start, end)
    # df = ms.interpolate(ts, location).fetch().reset_index()
    # df['time'] = pd.to_datetime(df['time']).dt.date
    # df = df.set_index('time')

    # planting_start, planting_end = get_planting_period(name, year)
    # planting_df = df.loc[planting_start:planting_end]

    # growth_start, growth_end = get_growth_period(name, year)
    # growth_df = df.loc[growth_start:growth_end]

    # pollination_start, pollination_end = get_pollination_period(name, year)
    # pollination_df = df.loc[pollination_start:pollination_end]

    # fill_start, fill_end = get_fill_period(name, year)
    # fill_df = df.loc[fill_start:fill_end]

    # harvest_start, harvest_end = get_harvest_period(name, year)
    # harvest_df = df.loc[harvest_start:harvest_end]

    # print(planting_df.head())
    # print(pollination_df.head())
    # print(get_prcp_normals(location))
    get_prcp_normals(location)
    return render(request, 'search/search.html')

def calculate_gdd(df):
    df['GDD'] = ((df['tmax'] + df['tmin']) / 2) - 10

def get_prcp_normals(location):
    stations = ms.stations.nearby(location, limit=10).reset_index()
    # station = station.iloc[0]
    # # ts = ms.daily(location, 1991, 2020)
    # ts = ms.normals(station['id'], 1991, 2020).fetch()
    # # prcp_df = ts['prcp']
    # print(ts)
    for i, station in stations.iterrows():
        ts = ms.normals(station['id'], 1991, 2020).fetch()
        if ts is not None and 'prcp' in ts.columns:
            print(ts[['prcp']])
        # ts = ms.normals(ms.Station(id='KI630'), 1991, 2020)
    # return ts.fetch()[['prcp']]

def get_planting_period(commodity_name, year):
    if commodity_name == 'corn':
        return [date(year, 4, 14), date(year, 5, 7)]
    
def get_growth_period(commodity_name, year):
    if commodity_name == 'corn':
        return [date(year, 6, 1), date(year, 6, 30)]
    
def get_pollination_period(commodity_name, year):
    if commodity_name == 'corn':
        return [date(year, 7, 1), date(year, 7, 14)]
    
def get_fill_period(commodity_name, year):
    if commodity_name == 'corn':
        return [date(year, 7, 21), date(year, 9, 14)]
    
def get_harvest_period(commodity_name, year):
    if commodity_name == 'corn':
        return [date(year, 9, 14), date(year, 11, 14)]