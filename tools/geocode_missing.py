"""Geocode SPLC symbols that have no coordinates, via OpenStreetMap Nominatim.

Tries the feature itself (name + city + state), then the city centre.
Writes data/splc_geocoded.csv: feature_name, City, State, lat, lon, precision
(feature | city), matched OSM name. Run once; build.py reads the CSV.
"""
import csv, json, os, time, urllib.parse, urllib.request
import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'data')
UA = {'User-Agent': 'monuments-lynchings-map/1.0 (research script)'}
PAUSE = 1.1  # Nominatim allows one request per second


def search(**q):
    url = 'https://nominatim.openstreetmap.org/search?' + urllib.parse.urlencode(dict(q, format='json', limit=1, countrycodes='us'))
    time.sleep(PAUSE)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        res = json.load(r)
    return res[0] if res else None


def missing():
    ws = openpyxl.load_workbook(os.path.join(DATA, 'splc_whose_heritage.xlsx'), read_only=True)['Whose Heritage Master']
    rows = list(ws.iter_rows(values_only=True))
    head = rows[0]
    for r in rows[1:]:
        if not r or not r[0]:
            continue
        d = dict(zip(head, r))
        if str(d.get('Coordinates') or '').replace(',', '').strip():
            continue
        yield d


def main():
    out = []
    for d in missing():
        name, city, county, state = (str(d.get(k) or '').strip() for k in ('feature_name', 'City', 'County', 'State'))
        hit, prec = None, ''
        if d.get('Symbol Type') == 'Roadway':
            hit = search(street=name, city=city, state=state) if city else None
        else:
            hit = search(q=', '.join(x for x in (name, city, state) if x))
        if hit:
            prec = 'feature'
        else:
            hit = search(city=city, state=state) if city else search(county=county, state=state)
            prec = 'city' if city else 'county'
        if hit:
            out.append([name, city, state, round(float(hit['lat']), 5), round(float(hit['lon']), 5), prec, hit.get('display_name', '')[:80]])
        print(prec if hit else 'NONE', '|', name, '|', city, state)
    with open(os.path.join(DATA, 'splc_geocoded.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['feature_name', 'City', 'State', 'lat', 'lon', 'precision', 'osm_match'])
        w.writerows(out)


if __name__ == '__main__':
    main()
