from django.core.management.base import BaseCommand, CommandError
import requests
import pandas as pd
import time
from historical_search_app.models import DailyWeather
from decouple import config

# DATA ALREADY ADDED FOR THESE STATIONS:
# [
# GHCND:USC00132789 (FAIRFIELD, IA US), GHCND:USC00131442 (CHEROKEE, IA US), 
# GHCND:USC00132864 (FAYETTE, IA US), GHCND:USC00139132 (WINTERSET 4 N, IA US),
# GHCND:USC00136151 (OAKLAND, IA US)
# ]
class Command(BaseCommand):
    help = "Populate historical daily weather data for inputted station"

    # Pass in format: populate_daily_weather {START_YEAR} {END_YEAR} "{STATION_ID}"
    # e.g. docker compose exec weather_commodity python manage.py populate_daily_weather 2000 2025 "GHCND:USC00131442"
    def add_arguments(self, parser):
        parser.add_argument('start', type=int)
        parser.add_argument('end', type=int)
        parser.add_argument('station', type=str)

    def handle(self, *args, **options):
        url = "https://www.ncei.noaa.gov/cdo-web/api/v2/data?"

        headers = {
            'token': "GMCZUuAHUWpoxCMvkioycbcYkKcTUogz" # Define a .env file and place your API key there
        }

        all_results = []

        # Max retrieval limit per request is 1 year, loop to grab year by year
        for year in range(options['start'], options['end'] + 1):
            start_date = f"{year}-01-01"
            end_date = f"{year}-12-31"

            params = {
                'datasetid': 'GHCND',
                'stationid': options['station'],
                'startdate': start_date,
                'enddate': end_date,
                'datatypeid': ['TMAX', 'TMIN', 'PRCP', 'AWND', 'SNOW'],
                'units': 'metric',
                'limit': 1000,
                'offset': 1
            }

            print(f"Retrieving {year} data")

            max_retries = 4
            while True:
                retry_attempts = 0
                # Retry a couple of times for API inconsistency
                while retry_attempts < max_retries:
                    try:
                        # Retrieve from NOAA CDO Daily Summaries
                        response = requests.get(url, headers=headers, params=params)
                        response.raise_for_status()
                        data = response.json()
                        break
                    except requests.exceptions.RequestException as e:
                        retry_attempts += 1
                        print(f"Fail, attempt {retry_attempts}: {e}")

                        if retry_attempts < max_retries:
                            time.sleep(1)
                        else:
                            print("Exiting, you will have to rerun")
                            return

                results = data.get('results', [])
                if not results:
                    break

                all_results.extend(results)

                # Pagination
                params['offset'] += params['limit']

                if params['offset'] > data['metadata']['resultset']['count']:
                    break

            # May not be necessary but to avoid capping on max requests per second
            time.sleep(1)

        # Convert to DataFrame
        df = pd.DataFrame(all_results)

        # Pivot table so TMAX, TMIN, PRCP, etc. become columns
        df = df.pivot_table(
            index='date',
            columns='datatype',
            values='value',
            aggfunc='first'
        ).reset_index()

        # Convert to date
        df["date"] = pd.to_datetime(df["date"]).dt.date

        records = df.to_dict(orient='records')

        objects = [
            DailyWeather(
                station_id=options['station'],
                date=r['date'],
                tmax=r.get('TMAX'),
                tmin=r.get('TMIN'),
                prcp=r.get('PRCP'),
                awnd=r.get('AWND'),
                snow=r.get('SNOW')
            )
            for r in records
        ]

        DailyWeather.objects.bulk_create(objects, batch_size=1000, ignore_conflicts=True)
        print("Finished creating and adding objects")