import math
from pathlib import Path
import re
import site
import time


ROOT = Path(__file__).resolve().parent
RADIUS_METERS = 100 * 1852


def fetch_flights(latitude, longitude, *, client=None):
    if client is None:
        site.addsitedir(str(ROOT / "sdk-deps"))
        from FlightRadarAPI import FlightRadar24API
        client = FlightRadar24API(timeout=7)

    bounds = client.get_bounds_by_point(latitude, longitude, RADIUS_METERS)
    flights = client.get_flights(bounds=bounds)
    now = time.time()
    aircraft = []
    for flight in flights:
        lat, lon, timestamp = flight.latitude, flight.longitude, flight.time
        if not all(isinstance(value, (int, float)) and math.isfinite(value)
                   for value in (lat, lon, timestamp)):
            continue
        if not (-90 <= lat <= 90 and -180 <= lon <= 180 and timestamp > 0):
            continue
        ident = str(flight.icao_24bit or "").lower()
        if not re.fullmatch(r"[0-9a-f]{6}", ident):
            ident = "fr24:" + str(flight.id)
        callsign = str(flight.callsign or "").strip().upper()
        number = str(flight.number or "").strip().upper()
        airline = str(flight.airline_icao or "").strip().upper()
        altitude = flight.altitude
        aircraft.append({
            "hex": ident,
            "lat": lat,
            "lon": lon,
            "seen_pos": max(0, now - timestamp),
            "flight": callsign,
            "number": number,
            "airline_icao": airline,
            "aircraft_type": str(flight.aircraft_code or "").strip().upper(),
            "heading": flight.heading if isinstance(flight.heading, (int, float)) and math.isfinite(flight.heading) else None,
            "altitude_ft": altitude if isinstance(altitude, (int, float)) and math.isfinite(altitude) else None,
        })
    return aircraft
