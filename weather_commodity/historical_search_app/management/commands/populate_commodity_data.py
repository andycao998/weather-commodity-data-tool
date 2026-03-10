from django.core.management.base import BaseCommand, CommandError
import pandas as pd
from historical_search_app.models import CommodityPrice
import time
import yfinance as yf

class Command(BaseCommand):
    help = "Populate historical daily commodity data"

    # Pass in format: populate_commodity_data {START_YEAR} {END_YEAR} "{SYMBOL}"
    # e.g. docker compose exec weather_commodity python manage.py populate_commodity_data 2000 2025 "ZC=F"
    def add_arguments(self, parser):
        parser.add_argument('start', type=int)
        parser.add_argument('end', type=int)
        parser.add_argument('symbol', type=str)

    def handle(self, *args, **options):
        # Map symbol to name
        commodity_names = {
            'ZC=F': 'Corn',
            'ZW=F': 'Wheat',            
            'ZO=F': 'Oats',
            'CT=F': 'Cotton',
            'CL=F': 'Crude Oil',
            'NG=F': 'Natural Gas'
        }

        max_retries = 4
        retry_attempts = 0

        while retry_attempts < max_retries:
            try:
                ticker = yf.Ticker(options['symbol'])
                
                start_date = f"{options['start']}-01-01"
                end_date = f"{options['end']}-12-31"
                print(f"Retrieving {options['symbol']} from {start_date} to {end_date}")

                data = ticker.history(start=start_date, end=end_date, actions=True)
                
                if data.empty:
                    raise ValueError(f"No data returned for {options['symbol']}")
                else:
                    break
            except Exception as e:
                retry_attempts += 1
                print(f"Fail, attempt {retry_attempts}: {e}")

                if retry_attempts < max_retries:
                    time.sleep(1)
                else:
                    print("Exiting, you will have to rerun")
                    return
                
        # Make date a column
        df = pd.DataFrame(data).reset_index()
        df['Date'] = pd.to_datetime(df['Date']).dt.date

        records = df.to_dict(orient='records')
        objects = [
            CommodityPrice(
                symbol=options['symbol'],
                name=commodity_names[options['symbol']],
                date=r['Date'],
                open=r.get('Open'),
                close=r.get('Close'),
                high=r.get('High'),
                low=r.get('Low'),
                volume=r.get('Volume')
            )
            for r in records
        ]
        
        CommodityPrice.objects.bulk_create(objects, batch_size=1000, ignore_conflicts=True)
        print("Finished creating and adding objects")

