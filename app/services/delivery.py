
from math import (
    radians,
    sin,
    cos,
    sqrt,
    asin,
    ceil,
)


CITY_CENTERS = {
    "Bengaluru": (12.9716, 77.5946),
    "Mumbai": (19.0760, 72.8777),
    "Delhi": (28.6139, 77.2090),
    "Hyderabad": (17.3850, 78.4867),
    "Chennai": (13.0827, 80.2707),
    "Pune": (18.5204, 73.8567),
}


AVERAGE_SPEED_KMPH = 25
ROAD_DISTANCE_FACTOR = 1.25
HANDLING_MINUTES = 3


def haversine_distance(
    lat1: float,
    lng1: float,
    lat2: float,
    lng2: float,
) -> float:

    earth_radius = 6371

    dlat = radians(lat2 - lat1)
    dlng = radians(lng2 - lng1)

    a = (
        sin(dlat / 2) ** 2
        + cos(radians(lat1))
        * cos(radians(lat2))
        * sin(dlng / 2) ** 2
    )

    return (
        2 * earth_radius
        * asin(sqrt(min(1.0, a)))
    )


def estimate_delivery(
    city: str,
    restaurant_lat: float,
    restaurant_lng: float,
    prep_minutes: int,
) -> dict:

    user_lat, user_lng = CITY_CENTERS[city]

    straight_distance = haversine_distance(
        user_lat,
        user_lng,
        restaurant_lat,
        restaurant_lng,
    )

    road_distance = (
        straight_distance * ROAD_DISTANCE_FACTOR
    )

    travel_minutes = ceil(
        road_distance / AVERAGE_SPEED_KMPH * 60
    )

    eta = (
        prep_minutes
        + travel_minutes
        + HANDLING_MINUTES
    )

    return {
        "distance_km": round(road_distance, 2),
        "prep_minutes": prep_minutes,
        "travel_minutes": travel_minutes,
        "handling_minutes": HANDLING_MINUTES,
        "eta_minutes": eta,
        "location_basis": "city_center_estimate",
    }
