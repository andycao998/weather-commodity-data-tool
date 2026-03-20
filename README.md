# Team 2 Final Project - CropCast

## Hypothesis 

Educational tool where users can search by agricultural commodities and visualize how prices moved in relation to weather and crop growth stages.

## Tools and Languages

- Python 3.14
- CSS
- HTML
- JavaScript
- Django Web Framework
- Psycopg3 -> "psycopg[binary]"
- PostgreSQL Database
- Docker
- Docker Compose
- Nginx Proxy Server
- MeteoStat Library - Weather Data
- YFinance Library - Commodity Data
- Pandas
- PWLF
- Charts.js

## Quickstart

Ensure Docker daemon is running in background first.

1. `docker compose up --build` (add `-d` flag to run in background detached mode)
2. To manually query and pull specifc commodity data (from Yahoo Finance) run:
   `docker compose exec weather_commodity python manage.py populate_commodity_data from_year_int_4_digits to_year_int_4_digits "commodity_ticker_string"` 
3. visit `localhost:8001` in browser

## Helpful Commands

`docker ps` - View all running containers with ids, names, etc.

`docker ps -a` View all containers including stopped containers

`docker exec -it <container_id> /bin/bash` - Enter a bash terminal inside the chosen container. TIP: run above command to obtain ID for container. Substitue 'bash' for 'sh' or any other shell to use inside, some may not be preinstalled.

`psql <db_name>` - Inside a postgresql container, or where psql is installed, to enter the postrges db

`\dt` - View tables inside of psql
