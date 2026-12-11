"""OSM (Overpass) javobi va fayllarni oʻqishni internetsiz tekshiradi."""
import json

from yolnazar import geo

# Soxta Overpass javobi: bitta koʻcha uch qismga boʻlingan, biri teskari yoʻnalishda
A = [(41.3000, 69.2400), (41.3010, 69.2410)]
B = [(41.3020, 69.2420), (41.3010, 69.2410)]          # teskari, A oxiriga ulanadi
C = [(41.3020, 69.2420), (41.3030, 69.2435)]
FAR = [(41.40, 69.40), (41.401, 69.401)]              # uzoqdagi boshqa qism
OVERPASS = {"elements": [
    {"type": "way", "id": i, "tags": {"name": "Sinov koʻchasi", "highway": "primary", "lanes": "4", "maxspeed": "60"},
     "geometry": [{"lat": a, "lon": b} for a, b in g]} for i, g in enumerate([A, B, C, FAR], 1)
] + [{"type": "node", "id": 99, "lat": 1, "lon": 2}]}


def test_parse_overpass_and_chain():
    ways = geo.parse_overpass(OVERPASS)
    assert len(ways) == 4
    chain = geo.chain_lines([w["coords"] for w in ways])
    assert len(chain) == 4  # A + B + C, FAR tashlab yuborildi
    assert geo.line_length(chain) > 300
    assert geo.osm_hints(ways)


def test_query_contains_names():
    q = geo.build_overpass_query("Amir Temur", "Toshkent")
    assert "Amir Temur" in q and "Toshkent" in q and "out geom" in q


def test_geojson_and_gpx():
    gj = {"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": {"type": "LineString", "coordinates": [[b, a] for a, b in A + C]}}]}
    assert len(geo.parse_geojson(json.dumps(gj))) == 4
    gpx = ('<gpx xmlns="http://www.topografix.com/GPX/1/1"><trk><trkseg>'
           + "".join(f'<trkpt lat="{a}" lon="{b}"/>' for a, b in A + C) + "</trkseg></trk></gpx>")
    assert len(geo.parse_gpx(gpx)) == 4
