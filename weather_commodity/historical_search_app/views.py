from django.shortcuts import render
from django.db.models import F, FloatField, ExpressionWrapper
from historical_search_app.models import DailyWeather, CommodityPrice
from datetime import date
import meteostat as ms
import pandas as pd
import json

def search(request):
    return render(request, 'search/search.html')

def data(request):
    station = request.GET.get('station')
    station_name = request.GET.get('station_name', station)
    temp = request.GET.get('temp')
    temp_unit = request.GET.get('temp_unit')
    precip = request.GET.get('precip')
    precip_unit = request.GET.get('precip_unit')
    cmd_ticker = request.GET.get('cmd_ticker')
    cmd_name = request.GET.get('cmd_name')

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

def get_data(station_id, target_temperature, temp_unit, target_precipitation, precip_unit, cmd_ticker):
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

def get_year_ranges(year):
    if year >= 2002:
        start = date((year - 2), 1, 1)
        end = date(year, 12, 31)
    elif year == 2001:
        start = date((year - 1), 1, 1)
        end = date((year + 1), 12, 31)
    elif year == 2000:
        start = date(year, 1, 1)
        end = date((year + 2), 12, 31)

    if year >= 2010:
        control_start = date((year - 10), 1, 1)
        control_end = date((year - 10), 12, 31)
    else:
        control_start = date((year + 10), 1, 1)
        control_end = date((year + 10), 12, 31)

    return start, end, control_start, control_end

def fetch_data(request):
    year = int(request.GET.get('year'))
    lat = float(request.GET.get('lat'))
    long = float(request.GET.get('long'))
    name = request.GET.get('commodity')

    commodity_tickers = {
        'corn': 'ZC=F',
        'wheat': 'ZW=F',
    }

    cmd_ticker = commodity_tickers.get(name)
    location = ms.Point(lat, long)

    # Adjust years on boundaries (e.g. 2000's 3-year range is 2000, 2001, 2002 instead of 1998, 1999, 2000)
    start, end, control_start, control_end = get_year_ranges(year)

    # Get 3 year-to-year for inputted year and also 10 year control
    central_df = get_station_data(location, start, end)
    control_df = get_station_data(location, control_start, control_end)

    # Interpolate step if using multiple stations, but this is very slow
    # df = ms.interpolate(ts, location).fetch().reset_index()

    central_df = join_weather_commodity_data(central_df, cmd_ticker)
    control_df = join_weather_commodity_data(control_df, cmd_ticker)

    # Precipitation correlated data formatting
    planting_start, _ = get_planting_period(name, year)
    _, harvest_end = get_harvest_period(name, year)
    prcp_df = central_df.loc[planting_start:harvest_end]
    prcp_normals = get_prcp_normals(location, year)
    prcp_df = prcp_df.join(prcp_normals, how='left')

    central_df['temp'] = central_df['temp'].bfill()
    control_df['temp'] = control_df['temp'].bfill()
    prcp_df = prcp_df.bfill()
    # print(prcp_df.head(40))

    # Organize and pass data to frontend charts
    context = {
        'title': json.dumps(f'{name.title()} and Weather Trends ({start.year}-{end.year})'),
        'labels': json.dumps(central_df.index.strftime('%Y-%m-%d').tolist()),
        'temp': central_df['temp'].tolist(),
        'prcp': central_df['prcp'].tolist(),
        'close': central_df['close'].tolist(),
        'title_control': json.dumps(f'{name.title()} and Weather Trends ({control_start.year})'),
        'labels_control': json.dumps(control_df.index.strftime('%Y-%m-%d').tolist()),
        'temp_control': control_df['temp'].tolist(),
        'prcp_control': control_df['prcp'].tolist(),
        'close_control': control_df['close'].tolist(),
        'corr_title': json.dumps(f'Precipitation and {name.title()} ({year})'),
        'corr_labels': json.dumps(prcp_df.index.strftime('%Y-%m-%d').tolist()),
        'corr_prcp': prcp_df['prcp'].tolist(),
        'corr_close': prcp_df['close'].tolist(),
        'corr_prcp_normals': prcp_df['prcp_normal'].tolist(),
    }

    return render(request, 'search/data.html', context)

def get_nearby_stations(location):
    stations = ms.stations.nearby(location, radius=200000).reset_index()

    # Get start attribute from inventory object and append to df
    for i, station in stations.iterrows():
        inv = ms.stations.inventory(station['id'])
        stations.loc[i, 'start'] = inv.start

    # Sort by oldest start dates
    stations['start'] = pd.to_datetime(stations['start'])
    stations.sort_values(by='start', inplace=True)
    return stations

def get_station_data(location, start, end):
    # Use nearby stations
    stations = get_nearby_stations(location)
    start = pd.Timestamp(year=start.year, month=1, day=1)

    # Find a station that has data for the start date and has basic temp and prcp data
    for _, station in stations.iterrows():
        if station['start'] <= start:
            df = ms.daily(station['id'], start, end).fetch()
            if df is not None and 'prcp' in df.columns and df['prcp'].notna().any() and 'temp' in df.columns and df['temp'].notna().any():
                break
    
    # Adjust indices
    df = df.reset_index()
    df['time'] = pd.to_datetime(df['time']).dt.date
    df = df.set_index('time')
    df.index.name = 'date'
    return df

def join_weather_commodity_data(weather_df, commodity):
    # Use the dates from weather side since commodity dates exclude weekends and holidays
    matching_dates = weather_df.index.tolist()

    # Get price objects from the same years
    commodity_qs = CommodityPrice.objects.filter(
        symbol=commodity,
        date__in=matching_dates
    ).values('date', 'close')
    # Adjust indices
    commodity_df = pd.DataFrame.from_records(commodity_qs)

    if commodity_df.empty:
        commodity_df = pd.DataFrame(columns=['date', 'close'])
        commodity_df['date'] = pd.Series(dtype='object')

    commodity_df['date'] = pd.to_datetime(commodity_df['date']).dt.date
    commodity_df = commodity_df.set_index('date')

    # Join weather + commodity
    combined_df = weather_df.join(commodity_df, how='left')

    # Backfill NaN prices
    combined_df['close'] = combined_df['close'].bfill()

    # Ensure index is of type datetime
    combined_df.index = pd.to_datetime(combined_df.index)

    # Take daily data and resample to weekly
    weekly_df = combined_df.resample('W').agg({
        'temp': 'mean',
        'prcp': 'sum',
        'close': 'last',
    })
    weekly_df['temp'] = weekly_df['temp'].round(2)

    return weekly_df



# This section WIP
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
def calculate_gdd(commodity_name, df):
    base_temp = 5
    if commodity_name == 'corn':
        base_temp = 10 # 10 degrees C = 50 degrees F
    df['gdd'] = ((df['tmax'] + df['tmin']) / 2) - base_temp

def get_prcp_normals(location, year):
    stations = get_nearby_stations(location)

    # Find normals from a station that had precipitation data
    for _, station in stations.iterrows():
        df = ms.normals(station['id'], 1991, 2020).fetch()
        if df is not None and 'prcp' in df.columns and df['prcp'].notna().any() and 'temp' in df.columns and df['temp'].notna().any():
            break
        
    # Convert monthly data to weeks to be used with other data
    df = df[['prcp']].reset_index()
    df['prcp'] = (df['prcp'] / 4.345).round(2) # Average number of weeks in a month
    df = df.rename(columns={'prcp': 'prcp_normal'})
    df['time'] = pd.to_datetime(dict(year=year, month=df['time'], day=1))
    df['time'] = df['time'].map(lambda x:
                            pd.date_range(
                                start=pd.to_datetime(x),
                                end=(pd.to_datetime(x) + pd.offsets.MonthEnd()),
                                freq='W'
                            ))
    df = df.explode('time')
    df['time'] = pd.to_datetime(df['time']).dt.date
    df = df.set_index('time')
    df.index.name = 'date'
    return df

def get_planting_period(commodity_name, year):
    if commodity_name == 'corn':
        return [date(year, 4, 14), date(year, 5, 7)]
    elif commodity_name == 'wheat':
        return [date(year - 1, 9, 15), date(year - 1, 10, 31)]

def get_growth_period(commodity_name, year):
    if commodity_name == 'corn':
        return [date(year, 6, 1), date(year, 6, 30)]
    elif commodity_name == 'wheat':
        return [date(year, 2, 1), date(year, 4, 30)]

def get_pollination_period(commodity_name, year):
    if commodity_name == 'corn':
        return [date(year, 7, 1), date(year, 7, 14)]
    elif commodity_name == 'wheat':
        return [date(year, 5, 15), date(year, 6, 15)]

def get_fill_period(commodity_name, year):
    if commodity_name == 'corn':
        return [date(year, 7, 21), date(year, 9, 14)]
    elif commodity_name == 'wheat':
        return [date(year, 5, 15), date(year, 6, 15)]

def get_harvest_period(commodity_name, year):
    if commodity_name == 'corn':
        return [date(year, 9, 14), date(year, 11, 14)]
    elif commodity_name == 'wheat':
        return [date(year, 5, 30), date(year, 8, 15)]