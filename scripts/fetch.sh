#!/bin/sh
# Download yearly production of New York wells into data/ny.csv. One request, about 30 MB.
set -eu
cd "$(dirname "$0")/.."
mkdir -p data
curl -sS --fail -A "welldecline-fetch/0.1" -G https://data.ny.gov/resource/mxea-iw3u.csv -o data/ny.csv \
  --data-urlencode '$select=api_wellno,cnty,well_typ,field,wl_status,prod_form,production,gas,water,oilprod,year' \
  --data-urlencode '$order=api_wellno,year' --data-urlencode '$limit=1000000'
wc -l data/ny.csv
