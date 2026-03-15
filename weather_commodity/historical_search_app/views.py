from django.shortcuts import render
from django.db.models import F, FloatField, ExpressionWrapper
from historical_search_app.models import DailyWeather, CommodityPrice
from datetime import date
import meteostat as ms
import pandas as pd
import json
import numpy as np
import pwlf

def search(request):
    return render(request, 'search/search.html')

def data(request):
    return render(request, 'search/data.html')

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
    year2 = (request.GET.get('year2'))
    lat = float(request.GET.get('lat'))
    long = float(request.GET.get('long'))
    name = request.GET.get('commodity', 'corn').lower()
    stage = request.GET.get('stage', 'pollination')
    variable = request.GET.get('variable', 'prcp')
    energy_ticker = request.GET.get('energy', 'CL=F')
    commodity_tickers = {
        'corn': 'ZC=F',
        'wheat': 'ZW=F',
        'oats': 'ZO=F',
        'cotton': 'CT=F'
    }

    cmd_ticker = commodity_tickers.get(name)
    location = ms.Point(lat, long)

    # Adjust years on boundaries (e.g. 2000's 3-year range is 2000, 2001, 2002 instead of 1998, 1999, 2000)
    start, end, control_start, control_end = get_year_ranges(year)

    if year2:
        year2 = int(year2)
        control_start = date(year2, 1, 1)
        control_end = date(year2, 12, 31)

    # Get 3 year-to-year for inputted year and also 10 year control
    central_df = get_station_data(location, start, end)
    control_df = get_station_data(location, control_start, control_end)

    # Interpolate step if using multiple stations, but this is very slow
    # df = ms.interpolate(ts, location).fetch().reset_index()

    # Charts #1 and #2 data
    central_df, daily_df = join_weather_commodity_data(central_df, cmd_ticker)
    control_df, _ = join_weather_commodity_data(control_df, cmd_ticker)

    # Charts #3 and #4 data - overview and attempt at correlation
    shown_df, corr_df, x1, y1, x2, y2, r, r2 = get_selected_variable_data(central_df, daily_df, name, year, location, variable, stage)
    dataset_1, dataset_2, shown_title, var_data_type, var_data_label_1, var_data_label_2, var_data_label_scale, var_data_border_color_1, var_data_background_color_1, var_data_border_color_2, var_data_background_color_2, corr_title, var_corr, var_corr_label, var_corr_label_x, var_corr_label_y, var_corr_border_color, var_corr_background_color = get_selected_variable_labels(name, year, start, end, variable)
    
    output_df, output_title, output_variable_name, xs, ys, low_bound, normal_bound, high_bound, low_mean, normal_mean, high_mean, total_mean, top_10_threshold, top_10_low_obs, top_10_low_pct, subtitle = predictor(request)

    # Highlight date ranges on the charts corresponding to crop-specific growth stages
    planting_periods = get_annotation_periods('planting', name, start.year, year, control_start.year)
    growth_periods = get_annotation_periods('growth', name, start.year, year, control_start.year)
    pollination_periods = get_annotation_periods('pollination', name, start.year, year, control_start.year)
    fill_periods = get_annotation_periods('fill', name, start.year, year, control_start.year)
    harvest_periods = get_annotation_periods('harvest', name, start.year, year, control_start.year)

    energy_names = {'CL=F': 'Crude Oil', 'NG=F': 'Natural Gas'}
    energy_df, energy_xy_x, energy_xy_y, energy_r, energy_r2, energy_label, energy_ticker, energy_border_color, energy_background_color = correlate_energy_commodity(
        cmd_ticker, energy_ticker, start, end
    )

    central_df = central_df.fillna(0)
    control_df = control_df.fillna(0)
    shown_df = shown_df.fillna(0)
    corr_df = corr_df.fillna(0)
    output_df = output_df.fillna(0)
    energy_df = energy_df.fillna(0)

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
        'title_var': json.dumps(shown_title),
        'labels_var': json.dumps(shown_df.index.strftime('%Y-%m-%d').tolist()),
        'var_data_type': json.dumps(var_data_type),
        'var_data_label_1': json.dumps(var_data_label_1),
        'var_data_label_2': json.dumps(var_data_label_2),
        'var_data_label_scale': json.dumps(var_data_label_scale),
        'var_data_border_color_1': json.dumps(var_data_border_color_1),
        'var_data_background_color_1': json.dumps(var_data_background_color_1),
        'var_data_border_color_2': json.dumps(var_data_border_color_2),
        'var_data_background_color_2': json.dumps(var_data_background_color_2),
        'var_data_1': shown_df[dataset_1].tolist(),
        'var_data_2': shown_df[dataset_2].tolist(),
        'close_var': shown_df['close'].tolist(),
        'title_corr': json.dumps(corr_title),
        'var_corr': corr_df[var_corr].tolist(),
        'var_corr_close': corr_df['close'].tolist(),
        'var_corr_label': json.dumps(var_corr_label),
        'var_corr_label_x': json.dumps(var_corr_label_x),
        'var_corr_label_y': json.dumps(var_corr_label_y),
        'var_corr_border_color': json.dumps(var_corr_border_color),
        'var_corr_background_color': json.dumps(var_corr_background_color),
        'x': [x1, x2],
        'y': [y1, y2],
        'rs': [round(r, 2), round(r2, 2)], 
        'planting_periods': json.dumps(planting_periods),
        'growth_periods': json.dumps(growth_periods),
        'pollination_periods': json.dumps(pollination_periods),
        'fill_periods': json.dumps(fill_periods),
        'harvest_periods': json.dumps(harvest_periods),
        'output_title': json.dumps(output_title),
        'output_var_name': json.dumps(output_variable_name),
        'output_var': output_df[variable].values.tolist(),
        'output_close': output_df['close'].values.tolist(),
        'output_x_seg': xs,
        'output_y_seg': ys,
        'output_low_bound': low_bound,
        'output_normal_bound': normal_bound,
        'output_high_bound': high_bound,
        'output_low_mean': low_mean,
        'output_normal_mean': normal_mean,
        'output_high_mean': high_mean,
        'output_total_mean': total_mean,
        'output_top_10_threshold': top_10_threshold,
        'output_top_10_low_obs': top_10_low_obs,
        'output_top_10_low_pct': top_10_low_pct,
        'output_subtitle': json.dumps(subtitle),
        'energy_selected': energy_ticker,
        'energy_title': json.dumps(f'{name.title()} vs. {energy_names.get(energy_ticker, energy_ticker)} ({start.year}-{end.year})'),
        'energy_labels': json.dumps(energy_df.index.strftime('%Y-%m-%d').tolist()) if not energy_df.empty else json.dumps([]),
        'energy_ag_close': energy_df['agriculture_close'].tolist() if not energy_df.empty else [],
        'energy_close': energy_df['energy_close'].tolist() if not energy_df.empty else [],
        'energy_label': json.dumps(energy_names.get(energy_ticker, energy_ticker)),
        'energy_scatter_x': energy_xy_x,
        'energy_scatter_y': energy_xy_y,
        'energy_r': round(energy_r, 2),
        'energy_r2': round(energy_r2, 2),
        'energy_corr_title': json.dumps(f'{name.title()} vs. {energy_names.get(energy_ticker, energy_ticker)} Correlation ({start.year}-{end.year})'),
        'energy_border_color': json.dumps(energy_border_color),
        'energy_background_color': json.dumps(energy_background_color),
        'commodity_name': name.title(),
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

def get_station_data(location, start, end, station_id=None):
    # Use nearby stations
    stations = get_nearby_stations(location)
    start = pd.Timestamp(year=start.year, month=1, day=1)

    if station_id:
        df = ms.daily(station_id, start, end).fetch()
    else:
        # Find a station that has data for the start date and has basic temp and prcp data
        for _, station in stations.iterrows():
            if station['start'] <= start:
                df = ms.daily(station['id'], start, end).fetch()
                if df is not None and 'prcp' in df.columns and df['prcp'].notna().any() and 'temp' in df.columns and df['temp'].notna().any():
                    # print(station['id'])
                    break
    
    # Adjust indices
    df = df.reset_index()
    df['time'] = pd.to_datetime(df['time']).dt.date
    df = df.set_index('time')
    df.index.name = 'date'
    # print(f'start: {start}, lat: {location.latitude}: {df.head()}')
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
    combined_df = combined_df.bfill()
    combined_df = combined_df.ffill()

    # Ensure index is of type datetime
    combined_df.index = pd.to_datetime(combined_df.index)

    # Take daily data and resample to weekly
    weekly_df = combined_df.resample('W').agg({
        'temp': 'mean',
        'tmin': 'mean',
        'tmax': 'mean',
        'prcp': 'sum',
        'close': 'last',
    })
    weekly_df = weekly_df.round(2)
    weekly_df = weekly_df.bfill()
    weekly_df = weekly_df.ffill()

    return weekly_df, combined_df

def get_selected_variable_data(central_df, daily_df, name, year, location, variable='prcp', stage='pollination'):
    # Get data depending on weather variable selection - both overview (show) and correlation charts
    # x1, y1 ... for plotting regression line. r and r2 for correlation and determination coefficients
    if variable == 'prcp':
        shown_df = show_precipitation(central_df, name, year, location)
        corr_df, x1, y1, x2, y2, r, r2 = correlate_precipitation(daily_df, name, stage)
    elif variable == 'h_stress':
        shown_df = show_heat_stress(central_df, name, year, daily_df)
        corr_df, x1, y1, x2, y2, r, r2 = correlate_heat_stress(daily_df, name, stage)
    elif variable == 'gdd':
        shown_df = show_growing_degree_days(central_df, name, year, daily_df)
        corr_df, x1, y1, x2, y2, r, r2 = correlate_growing_degree_days(daily_df, name, stage)

    return shown_df, corr_df, x1, y1, x2, y2, r, r2

# Big dump of labels, titles, colors, and dataset names depending on selections of weather variable and growth stage
def get_selected_variable_labels(name, year, start, end, variable='prcp'):
    if variable == 'prcp':
        dataset_1 = 'prcp'
        dataset_2 = 'prcp_normal'
        shown_title = f'Precipitation and {name.title()} ({year})'
        var_data_type = 'bar'
        var_data_label_1 = 'Precipitation (mm)'
        var_data_label_2 = 'Precipitation Normal (mm)'
        var_data_label_scale = 'Precipitation (mm)'
        var_data_border_color_1 = 'rgba(54, 162, 235, 0.95)'
        var_data_background_color_1 = 'rgba(54, 162, 235, 0.45)'
        var_data_border_color_2 = 'rgba(0, 0, 255, 0.7)'
        var_data_background_color_2 = 'rgba(0, 0, 255, 0.2)'
        corr_title = f'Precipitation vs. {name.title()} ({start.year}-{end.year})'
        var_corr = 'prcp'
        var_corr_label = '(Precipitation, Closing Price)'
        var_corr_label_x = 'Rolling 7-Day Total Precipitation (mm)'
        var_corr_label_y = '3-Week Lagged Price'
        var_corr_border_color = 'rgba(54, 162, 235, 0.95)'
        var_corr_background_color = 'rgba(54, 162, 235, 0.45)'
    elif variable == 'h_stress':
        dataset_1 = 'h_stress'
        dataset_2 = 'tmax'
        shown_title = f'Temperature and {name.title()} ({year})'
        var_data_type = 'bar'
        var_data_label_1 = 'Heat Stress Intensity (°C above threshold)'
        var_data_label_2 = 'Max Temperature (°C)'
        var_data_label_scale = 'Temperature (°C)'
        var_data_border_color_1 = 'rgba(255, 0, 184, 0.8)'
        var_data_background_color_1 = 'rgba(255, 0, 184, 0.4)'
        var_data_border_color_2 = 'rgba(255, 0, 0, 0.7)'
        var_data_background_color_2 = 'rgba(255, 0, 0, 0.3)'
        corr_title = f'Heat Stress vs. {name.title()} ({start.year}-{end.year})'
        var_corr = 'h_stress'
        var_corr_label = '(Heat Stress Intensity, Closing Price)'
        var_corr_label_x = 'Rolling 7-Day Heat Stress Intensity'
        var_corr_label_y = '3-Week Lagged Price'
        var_corr_border_color = 'rgba(255, 0, 184, 0.8)'
        var_corr_background_color = 'rgba(255, 0, 184, 0.4)'
    elif variable == 'gdd':
        dataset_1 = 'gdd'
        dataset_2 = 'temp'
        shown_title = f'Growing Degree Days and {name.title()} ({year})'
        var_data_type = 'bar'
        var_data_label_1 = 'Accumulated Growing Degree Days (°C)'
        var_data_label_2 = 'Average Temperature (°C)'
        var_data_label_scale = 'Growing Degree Days (°C) / Temperature (°C)'
        var_data_border_color_1 = 'rgba(41, 195, 0, 0.8)'
        var_data_background_color_1 = 'rgba(41, 195, 0, 0.3)'
        var_data_border_color_2 = 'rgba(255, 99, 132, 0.8)'
        var_data_background_color_2 = 'rgba(255, 99, 132, 0.3)'
        corr_title = f'Growing Degree Days vs. {name.title()} ({start.year}-{end.year})'
        var_corr = 'gdd'
        var_corr_label = '(Growing Degree Days, Closing Price)'
        var_corr_label_x = 'Growing Degree Days Deviation from Mean'
        var_corr_label_y = '3-Week Lagged Price'
        var_corr_border_color = 'rgba(41, 195, 0, 0.8)'
        var_corr_background_color = 'rgba(41, 195, 0, 0.3)'

    return dataset_1, dataset_2, shown_title, var_data_type, var_data_label_1, var_data_label_2, var_data_label_scale, var_data_border_color_1, var_data_background_color_1, var_data_border_color_2, var_data_background_color_2, corr_title, var_corr, var_corr_label, var_corr_label_x, var_corr_label_y, var_corr_border_color, var_corr_background_color

# Depending on growth stage selection. Currently hardcoded until other commodities are added
def segment_by_stage(name, df, stage='pollination'):
    if stage == 'planting':
        start, end = get_planting_period(name, 2000) # Year doesn't matter in this case
    elif stage == 'growth':
        start, end = get_growth_period(name, 2000)
    elif stage == 'fill':
        start, end = get_fill_period(name, 2000)
    elif stage == 'harvest':
        start, end = get_harvest_period(name, 2000)
    else: # pollination
        start, end = get_pollination_period(name, 2000)

    if start.month == end.month:
        df = df[(df.index.month == start.month) & (df.index.day >= start.day) & (df.index.day <= end.day)]
    else:
        df = df[((df.index.month == start.month) & (df.index.day >= start.day)) |
                ((df.index.month == end.month) & (df.index.day <= end.day))]
    
    return df

def show_precipitation(df, name, year, location):
    planting_start, _ = get_planting_period(name, year)
    _, harvest_end = get_harvest_period(name, year)

    # Shows precipitation and precipitation normals during the growing season
    prcp_df = df.loc[planting_start:harvest_end]
    prcp_normals = get_prcp_normals(location, year)
    prcp_df = prcp_df.join(prcp_normals, how='left')
    prcp_df = prcp_df.bfill()

    return prcp_df

def correlate_energy_commodity(agriculture_ticker, energy_ticker, start, end):
    commodities = {
        'CL=F': 'Crude Oil',
        'NG=F': 'Natural Gas'
    }

    commodities_colors = {
        'CL=F': ['rgba(101, 67, 33, 0.8)', 'rgba(101, 67, 33, 0.4)'],
        'NG=F': ['rgba(75, 0, 130, 0.8)', 'rgba(75, 0, 130, 0.4)']
    }

    agirculture_q = CommodityPrice.objects.filter(symbol=agriculture_ticker, date__range=[start,end]).values('date', 'close')

    agirculture_df = pd.DataFrame.from_records(agirculture_q)

    energy_q = CommodityPrice.objects.filter(symbol=energy_ticker, date__range=[start,end]).values('date', 'close')

    energy_df = pd.DataFrame.from_records(energy_q)

    if agirculture_df.empty or energy_df.empty:
        return pd.DataFrame(), [], [], 0, 0, '', ''
    
    agirculture_df['date'] = pd.to_datetime(agirculture_df['date'])
    energy_df['date'] = pd.to_datetime(energy_df['date'])

    agirculture_df = agirculture_df.rename(columns={'close': 'agriculture_close'}).set_index('date')
    energy_df = energy_df.rename(columns={'close': 'energy_close'}).set_index('date')

    agriculture_weekly = agirculture_df.resample('W').agg({'agriculture_close': 'last'}).dropna()
    energy_weekly = energy_df.resample('W').agg({'energy_close': 'last'}).dropna()

    inner_join = agriculture_weekly.join(energy_weekly, how='inner').dropna()

    if inner_join.empty or len(inner_join) < 3:
        return pd.DataFrame(), [], [], 0, 0, 0, 0

    x = inner_join['energy_close'].values
    y = inner_join['agriculture_close'].values

    x1, y1, x2, y2, r, r2 = calculate_corr_values(x, y) 

    colors = commodities_colors.get(energy_ticker, energy_ticker)

    return inner_join, [x1, x2], [y1, y2], r, r2, commodities.get(energy_ticker, energy_ticker), energy_ticker, colors[0], colors[1]

def correlate_precipitation(df, name, stage='pollination'):
    prcp_df = df[['prcp', 'close']]
    prcp_df = prcp_df.bfill()
    prcp_df['prcp'] = prcp_df['prcp'].rolling(window=7).sum() # Rolling 7-day total precipitation
    prcp_df['close'] = prcp_df['close'].shift(-21) # 3 weeks lag
    
    prcp_df = segment_by_stage(name, prcp_df, stage)
    prcp_df['prcp'] = prcp_df['prcp'].fillna(0)
    x = prcp_df['prcp'].values
    y = prcp_df['close'].values

    x1, y1, x2, y2, r, r2 = calculate_corr_values(x, y)
    return prcp_df, x1, y1, x2, y2, r, r2

def show_heat_stress(df, name, year, daily_df):
    planting_start, _ = get_planting_period(name, year)
    _, harvest_end = get_harvest_period(name, year)

    # Shows heat stress intensity and max temperatures during the growing season
    temp_df = df.loc[planting_start:harvest_end]
    calculate_heat_stress(name, daily_df)
    daily_df = daily_df.resample('W').agg({
        'h_stress': 'sum'
    })
    temp_df = temp_df.join(daily_df['h_stress'], how='left')
    temp_df = temp_df.bfill()

    return temp_df

def correlate_heat_stress(df, name, stage='pollination'):
    calculate_heat_stress(name, df)
    h_stress_df = df[['h_stress', 'close']]
    h_stress_df = h_stress_df.bfill()
    h_stress_df['h_stress'] = h_stress_df['h_stress'].rolling(window=7).sum()
    h_stress_df['close'] = h_stress_df['close'].shift(-21)
    
    h_stress_df = segment_by_stage(name, h_stress_df, stage)

    x = h_stress_df['h_stress'].values
    y = h_stress_df['close'].values
    
    x1, y1, x2, y2, r, r2 = calculate_corr_values(x, y)

    return h_stress_df, x1, y1, x2, y2, r, r2

def show_growing_degree_days(df, name, year, daily_df):
    planting_start, _ = get_planting_period(name, year)
    _, harvest_end = get_harvest_period(name, year)

    temp_df = df.loc[planting_start:harvest_end]
    calculate_gdd(name, daily_df)
    daily_df = daily_df.resample('W').agg({
        'gdd': 'sum'
    })

    temp_df = temp_df.join(daily_df['gdd'], how='left')
    temp_df = temp_df.bfill()

    return temp_df

# Could use work, I've tried a lot of things but maybe GDD isn't as correlated with price as expected or I'm calculating wrong
def correlate_growing_degree_days(df, name, stage='pollination'):
    calculate_gdd(name, df)
    gdd_df = df[['gdd', 'close']]
    gdd_df = gdd_df.bfill()
    
    temp_df = gdd_df.copy()
    temp_df = segment_by_stage(name, temp_df, stage)
    mean_gdd = temp_df['gdd'].mean()

    gdd_df['gdd'] = (gdd_df['gdd']).clip(upper=30) - mean_gdd
    gdd_df['close'] = gdd_df['close'].shift(-21)
    # gdd_df['close'] = gdd_df['close'].pct_change(21)
    
    gdd_df = segment_by_stage(name, gdd_df, stage)

    x = gdd_df['gdd'].values
    y = gdd_df['close'].values

    x1, y1, x2, y2, r, r2 = calculate_corr_values(x, y)

    return gdd_df, x1, y1, x2, y2, r, r2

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

def get_temp_normals(location, year):
    stations = get_nearby_stations(location)

    # Find normals from a station that had temperature data
    for _, station in stations.iterrows():
        df = ms.normals(station['id'], 1991, 2020).fetch()
        if df is not None and 'temp' in df.columns and df['prcp'].notna().any() and 'temp' in df.columns and df['temp'].notna().any():
            break
        
    # Convert monthly data to weeks to be used with other data
    df = df[['temp']].reset_index()
    df = df.rename(columns={'temp': 'temp_normal'})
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

def calculate_corr_values(x, y):
    # Some data may be all 0s (e.g. heat stress during planting stage) so handle this
    if np.all(x==0):
        m = 0
        b = float(np.mean(y))
        r = 0
        r2 = 0
    else:
        m, b = np.polyfit(x, y, 1)
        corr_matrix = np.corrcoef(x, y)
        r = corr_matrix[0, 1]
        r2 = r ** 2

    # Get points for regression line
    x1 = float(x.min())
    x2 = float(x.max())
    y1 = float(m * x1 + b)
    y2 = float(m * x2 + b)

    return x1, y1, x2, y2, r, r2

def calculate_heat_stress(commodity_name, df):
    stress_temp = 30
    if commodity_name == 'corn':
        stress_temp = 32 # 32 degrees C = 90 degrees F
    elif commodity_name == 'wheat':
        stress_temp = 30 # 30 degrees C = 86 degrees F
    elif commodity_name == 'oats':
        stress_temp = 30 # 30 degrees C = 86 degrees F
    elif commodity_name == 'cotton':
        stress_temp = 35 # 35 degrees C = 95 degrees F

    # Heat stress = number of degrees above the threshold temperature, with a 2 degree buffer where stress is half as impactful (so there is more data - anywhere from 30-35 C is considered some level of stress anyways)
    df['h_stress'] = np.where(df['tmax'] > stress_temp, 
                              (df['tmax'] - stress_temp) + 1, 
                              np.where(df['tmax'] >= (stress_temp - 2), 
                                       0.5 * (df['tmax'] - (stress_temp - 2)), 
                                       0))

def calculate_gdd(commodity_name, df):
    base_temp = 5
    if commodity_name == 'corn':
        base_temp = 10 # 10 degrees C = 50 degrees F
    elif commodity_name == 'wheat':
        base_temp = 0 # 0 degrees C = 32 degrees F
    elif commodity_name == 'oats':
        base_temp = 0 # 0 degrees C = 32 degrees F
    elif commodity_name == 'cotton':
        base_temp = 15.5 # 15.5 degrees C = 60 degrees F

    # Take average temp for the day and subtract crop-specific base temp
    df['gdd'] = (df['temp'] - base_temp).clip(lower=0)

def get_annotation_periods(stage, name, start_year, central_year, control_year):
    stage_map = {
        'planting': get_planting_period,
        'growth': get_growth_period,
        'pollination': get_pollination_period,
        'fill': get_fill_period,
        'harvest': get_harvest_period,
    }

    periods = []
    start_period, end_period = stage_map[stage](name, start_year)

    # Wheat planting period starts the year before the selected year so do a little manipulation
    if name == 'wheat' and stage == 'planting':
        periods.extend([start_period.replace(year=start_year).strftime('%Y-%m-%d'), end_period.replace(year=start_year).strftime('%Y-%m-%d')])
    else:
        periods.extend([start_period.strftime('%Y-%m-%d'), end_period.strftime('%Y-%m-%d')])
    periods.extend([start_period.replace(year=start_year + 1).strftime('%Y-%m-%d'), end_period.replace(year=start_year + 1).strftime('%Y-%m-%d')])
    periods.extend([start_period.replace(year=start_year + 2).strftime('%Y-%m-%d'), end_period.replace(year=start_year + 2).strftime('%Y-%m-%d')])
    if name == 'wheat' and stage == 'planting':
        periods.extend([start_period.replace(year=central_year - 1).strftime('%Y-%m-%d'), end_period.replace(year=central_year - 1).strftime('%Y-%m-%d')])
    else:
        periods.extend([start_period.replace(year=central_year).strftime('%Y-%m-%d'), end_period.replace(year=central_year).strftime('%Y-%m-%d')])
    periods.extend([start_period.replace(year=control_year).strftime('%Y-%m-%d'), end_period.replace(year=control_year).strftime('%Y-%m-%d')])

    return periods

def get_planting_period(commodity_name, year):
    if commodity_name == 'corn':
        return [date(year, 4, 14), date(year, 5, 7)]
    elif commodity_name == 'wheat':
        return [date(year - 1, 9, 15), date(year - 1, 10, 31)]
    elif commodity_name == "oats":
        return [date(year, 3, 15), date(year, 4, 30)]
    elif commodity_name == 'cotton':
        return [date(year, 4, 14), date(year, 5, 21)]

def get_growth_period(commodity_name, year):
    if commodity_name == 'corn':
        return [date(year, 6, 1), date(year, 6, 30)]
    elif commodity_name == 'wheat':
        return [date(year, 2, 1), date(year, 4, 30)]
    elif commodity_name == "oats":
        return [date(year, 5, 1), date(year, 6, 15)]
    elif commodity_name == 'cotton':
        return [date(year, 5, 21), date(year, 6, 30)]

def get_pollination_period(commodity_name, year):
    if commodity_name == 'corn':
        return [date(year, 7, 1), date(year, 7, 14)]
    elif commodity_name == 'wheat':
        return [date(year, 5, 15), date(year, 5, 30)]
    elif commodity_name == "oats":
        return [date(year, 6, 15), date(year, 7, 5)]
    elif commodity_name == 'cotton':
        return [date(year, 6, 30), date(year, 7, 21)]

def get_fill_period(commodity_name, year):
    if commodity_name == 'corn':
        return [date(year, 7, 21), date(year, 9, 14)]
    elif commodity_name == 'wheat':
        return [date(year, 5, 30), date(year, 6, 30)]
    elif commodity_name == "oats":
        return [date(year, 7, 5), date(year, 7, 25)]
    elif commodity_name == 'cotton':
        return [date(year, 7, 21), date(year, 9, 14)]

def get_harvest_period(commodity_name, year):
    if commodity_name == 'corn':
        return [date(year, 9, 14), date(year, 11, 14)]
    elif commodity_name == 'wheat':
        return [date(year, 6, 30), date(year, 7, 15)]
    elif commodity_name == "oats":
        return [date(year, 7, 25), date(year, 8, 30)]
    elif commodity_name == 'cotton':
        return [date(year, 9, 15), date(year, 10, 31)]

def correlate_precipitation_prct(df, name, end, stage='pollination'):
    prcp_df = df[['prcp', 'close']]
    prcp_df = prcp_df.bfill()
    prcp_df['prcp'] = prcp_df['prcp'].rolling(window=7).sum() # Rolling 7-day total precipitation

    post_harvest_df = df[(df.index.month == end.month + 1) & (df.index.day >= max(1, end.day - 14)) & (df.index.day <= end.day)]
    post_harvest_price = post_harvest_df.groupby(post_harvest_df.index.year)['close'].mean()
    prcp_df['year'] = prcp_df.index.year
    prcp_df = prcp_df.join(post_harvest_price.rename('post_harvest_price'), on='year')
    prcp_df['close'] = ((prcp_df['post_harvest_price'] - prcp_df['close']) / prcp_df['close']) * 100
    
    prcp_df = segment_by_stage(name, prcp_df, stage)
    prcp_df['prcp'] = prcp_df['prcp'].fillna(0)

    return prcp_df

def correlate_heat_stress_prct(df, name, end, stage='pollination'):
    calculate_heat_stress(name, df)
    print(df[date(2012, 8, 1):date(2012, 8, 31)])
    h_stress_df = df[['h_stress', 'close']]
    h_stress_df = h_stress_df.bfill()
    h_stress_df['h_stress'] = h_stress_df['h_stress'].rolling(window=7).sum()

    post_harvest_df = df[(df.index.month == end.month + 1) & (df.index.day >= max(1, end.day - 14)) & (df.index.day <= end.day)]
    post_harvest_price = post_harvest_df.groupby(post_harvest_df.index.year)['close'].mean()
    h_stress_df['year'] = h_stress_df.index.year
    h_stress_df = h_stress_df.join(post_harvest_price.rename('post_harvest_price'), on='year')
    h_stress_df['close'] = (h_stress_df['post_harvest_price'] - h_stress_df['close']) / h_stress_df['close'] * 100

    h_stress_df = segment_by_stage(name, h_stress_df, stage)
    h_stress_df['h_stress'] = h_stress_df['h_stress'].fillna(0)

    return h_stress_df

def predictor(request):
    name = request.GET.get('commodity', 'corn').lower()
    stage = request.GET.get('stage', 'pollination')
    variable = request.GET.get('variable', 'prcp')
    commodity_tickers = {
        'corn': 'ZC=F',
        'wheat': 'ZW=F',
        'cotton': 'CT=F',
        'oats': 'ZO=F',
    }
    cmd_ticker = commodity_tickers.get(name)

    locations = {
        'corn': ms.Point(41.15, -91.1),
        'wheat': ms.Point(41.15, -91.1),
        'cotton': ms.Point(33.80104624556597, -101.07421875),
        'oats': ms.Point(45.25, -94.1),
    }
    location = locations.get(name)

    variables = {
        'prcp': 'Precipitation',
        'h_stress': 'Heat Stress',
        # 'gdd': 'Growing Degree Days',
    }

    _, end_harvest = get_harvest_period(name, 2000)

    try:
        df = pd.read_csv(f'historical_search_app/static/save_data/{name}_{stage}_{variable}_agg.csv')
    except FileNotFoundError:
        if name == 'cotton':
            df = get_station_data(location, date(2000, 1, 1), date(2025, 12, 31), '72363')
        else:
            df = get_station_data(location, date(2000, 1, 1), date(2025, 12, 31))

        _, daily_df = join_weather_commodity_data(df, cmd_ticker)
        if variable == 'prcp':
            # corr_df = correlate_precipitation(daily_df, name, stage, prct)
            df = correlate_precipitation_prct(daily_df, name, end_harvest, stage)
        elif variable == 'h_stress':
            df = correlate_heat_stress_prct(daily_df, name, end_harvest, stage)

        # df = corr_df[0]
        df.to_csv(f'historical_search_app/static/save_data/{name}_{stage}_{variable}_agg.csv')

    # print(df)
    # df['date'] = pd.to_datetime(df['date'])
    if 'date' in df.columns:
        df.index = pd.to_datetime(df['date'])
    df = df[(df.index.year >= 2015) & (df.index.year <= 2025)]
    x = df[variable].values
    y = df['close'].values

    breaks = {
        'corn-planting-prcp': [min(x), 12.7, max(x)],
        'corn-growth-prcp': [min(x), 12.7, 29.2, 66, max(x)],
        'corn-pollination-prcp': [min(x), max(x)],
        'corn-fill-prcp': [min(x), max(x)],
        'corn-harvest-prcp': [min(x), max(x)],
        'corn-planting-h_stress': [min(x), 2, 5, max(x)],
        'corn-growth-h_stress': [min(x), max(x)],
        'corn-pollination-h_stress': [min(x), 2, 5, max(x)],
        'corn-fill-h_stress': [min(x), 2, 5, max(x)],
        'corn-harvest-h_stress': [min(x), 2, 5, max(x)],
        'wheat-planting-prcp': [min(x), max(x)],
        'wheat-growth-prcp': [min(x), 5, 26, max(x)],
        'wheat-pollination-prcp': [min(x), 5, 29.2, max(x)],
        'wheat-fill-prcp': [min(x), 5, 29.2, max(x)],
        'wheat-harvest-prcp': [min(x), 29.2, max(x)],
        'wheat-planting-h_stress': [min(x), 2, 5, max(x)],
        'wheat-growth-h_stress': [min(x), 2, 5, max(x)],
        'wheat-pollination-h_stress': [min(x), 4, max(x)],
        'wheat-fill-h_stress': [min(x), 5, max(x)],
        'wheat-harvest-h_stress': [min(x), 2, 5, max(x)],
        'cotton-planting-prcp': [min(x), 20, max(x)],
        'cotton-growth-prcp': [min(x), 40, max(x)],
        'cotton-pollination-prcp': [min(x), 25.9, max(x)],
        'cotton-fill-prcp': [min(x), 28, max(x)],
        'cotton-harvest-prcp': [min(x), 29.2, max(x)],
        'cotton-planting-h_stress': [min(x), 2, max(x)],
        'cotton-growth-h_stress': [min(x), max(x)],
        'cotton-pollination-h_stress': [min(x), 23, max(x)],
        'cotton-fill-h_stress': [min(x), 5, max(x)],
        'cotton-harvest-h_stress': [min(x), max(x)],
        'oats-planting-prcp': [min(x), max(x)],
        'oats-growth-prcp': [min(x), max(x)],
        'oats-pollination-prcp': [min(x), 42, max(x)],
        'oats-fill-prcp': [min(x), 50, max(x)],
        'oats-harvest-prcp': [min(x), max(x)],
        'oats-planting-h_stress': [min(x), 2, 5, max(x)],
        'oats-growth-h_stress': [min(x), 4, max(x)],
        'oats-pollination-h_stress': [min(x), 4, max(x)],
        'oats-fill-h_stress': [min(x), max(x)],
        'oats-harvest-h_stress': [min(x), 5, max(x)],
    }

    ranges = {
        'corn-low-prcp': [float(min(x)), 20],
        'corn-normal-prcp': [38.1, 63.5],
        'corn-high-prcp': [76.2, float(max(x))],
        'corn-low-h_stress': [float(min(x)), 2],
        'corn-normal-h_stress': [2, 5],
        'corn-high-h_stress': [5, float(max(x)) if max(x) > 5 else 7],
        # 'corn-low-gdd': [float(min(x)), 70],
        # 'corn-normal-gdd': [70, 140],
        # 'corn-high-gdd': [140, float(max(x)) if max(x) > 140 else 180],
        'wheat-low-prcp': [float(min(x)), 5],
        'wheat-normal-prcp': [6, 30],
        'wheat-high-prcp': [38, float(max(x))],
        'wheat-low-h_stress': [float(min(x)), 2],
        'wheat-normal-h_stress': [2, 4],
        'wheat-high-h_stress': [4, float(max(x)) if max(x) > 5 else 7],
        'cotton-low-prcp': [float(min(x)), 13],
        'cotton-normal-prcp': [19, 50],
        'cotton-high-prcp': [63, float(max(x))],
        'cotton-low-h_stress': [float(min(x)), 3],
        'cotton-normal-h_stress': [3, 5],
        'cotton-high-h_stress': [5, float(max(x)) if max(x > 5) else 7],
        'oats-low-prcp': [float(min(x)), 10],
        'oats-normal-prcp': [15, 37],
        'oats-high-prcp': [50, float(max(x))],
        'oats-low-h_stress': [float(min(x)), 2],
        'oats-normal-h_stress': [2, 4],
        'oats-high-h_stress': [4, float(max(x)) if max(x) > 5 else 7],
    }

    model = pwlf.PiecewiseLinFit(x, y)
    x_segments = breaks.get(f'{name}-{stage}-{variable}')
    model.fit_with_breaks(x_segments)
    # x_segments = np.linspace(min(x), max(x), num=5)
    # x_segments = model.fit(2)
    y_segments = model.predict(x_segments)

    x_segments = [float(x) for x in x_segments]
    y_segments = y_segments.tolist()

    print(x_segments)
    print(y_segments)

    low_bound = ranges.get(f'{name}-low-{variable}')
    normal_bound = ranges.get(f'{name}-normal-{variable}')
    high_bound = ranges.get(f'{name}-high-{variable}')

    low_mean = round(df[df[variable] <= low_bound[1]]['close'].mean(), 2)
    # print(f'std: {df[df[variable] <= low_bound[1]]['close'].std()}, n={len(df[df[variable] <= low_bound[1]]['close'])}')
    normal_mean = round(df[(df[variable] > normal_bound[0]) &
                           (df[variable] < normal_bound[1])]['close'].mean(), 2)
    if np.isnan(normal_mean):
        normal_mean = 0
    # print(f'std: {df[(df[variable] > normal_bound[0]) &
    #                        (df[variable] < normal_bound[1])]['close'].std()}, n={len(df[(df[variable] > normal_bound[0]) &
    #                        (df[variable] < normal_bound[1])]['close'])}')
    high_mean = round(df[df[variable] >= high_bound[0]]['close'].mean(), 2)
    if np.isnan(high_mean):
        high_mean = 0
    # print(f'std: {df[df[variable] >= high_bound[0]]['close'].std()}, n={len(df[df[variable] >= high_bound[0]]['close'])}')
    total_mean = round(df['close'].mean(), 2)
    top_10_threshold = round(df['close'].quantile(0.9), 2)
    top_10_low_var = df[(df['close'] >= top_10_threshold) & (df[variable] <= low_bound[1])]
    top_10_low_obs = round((len(top_10_low_var) / len(df[df[variable] <= low_bound[1]]) * 100), 2)
    top_10_low_pct = round((len(top_10_low_var) / len(df[(df['close'] >= top_10_threshold)]) * 100), 2)

    title = variables.get(f'{variable}') + f' vs. {name.title()} (2015-2025)'
    subtitle = f'Seasonal Benchmark with {(end_harvest + pd.DateOffset(months=1)).strftime('%B')} Post-Harvest Average'

    return df, title, variables.get(f'{variable}'), x_segments, y_segments, low_bound, normal_bound, high_bound, low_mean, normal_mean, high_mean, total_mean, top_10_threshold, top_10_low_obs, top_10_low_pct, subtitle
