from math import asin,ceil,cos,radians,sin,sqrt

from ..core.config import settings

EARTH_RADIUS_KM=6371

CITY_CENTRES={
    "Bengaluru":(12.9716,77.5946),
    "Mumbai":(19.0760,72.8777),
    "Delhi":(28.6139,77.2090),
    "Hyderabad":(17.3850,78.4867),
    "Chennai":(13.0827,80.2707),
    "Pune":(18.5204,73.8567),
}

CITY_ALIASES={"bangalore":"Bengaluru"}


def normalize_city(city:str)->str:
    key=city.strip().casefold()

    if key in CITY_ALIASES:
        return CITY_ALIASES[key]

    for name in CITY_CENTRES:
        if name.casefold()==key:
            return name

    raise ValueError(f"City must be one of: {', '.join(CITY_CENTRES)}")


def haversine_km(lat1:float,lng1:float,lat2:float,lng2:float)->float:
    lat1,lng1,lat2,lng2=map(radians,(lat1,lng1,lat2,lng2))

    a=(
        sin((lat2-lat1)/2)**2
        +cos(lat1)*cos(lat2)*sin((lng2-lng1)/2)**2
    )
    return 2*EARTH_RADIUS_KM*asin(sqrt(a))


def travel_minutes(restaurant,user)->float:
    distance=haversine_km(restaurant.lat,restaurant.lng,user.lat,user.lng)
    return distance/settings.avg_speed_kmph*60+settings.handoff_minutes


def eta_minutes(prep_minutes:int,restaurant,user)->int:
    return ceil(prep_minutes+travel_minutes(restaurant,user))
