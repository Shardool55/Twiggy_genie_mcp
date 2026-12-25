from types import SimpleNamespace

import pytest

from twiggy_genie_mcp.backend.services.eta import (
    eta_minutes,haversine_km,normalize_city,travel_minutes
)

USER=SimpleNamespace(lat=12.9716,lng=77.5946)


def test_same_place_is_zero_km():
    assert haversine_km(12.9,77.5,12.9,77.5)==0


def test_one_degree_of_latitude_is_about_111_km():
    assert haversine_km(12,77,13,77)==pytest.approx(111.2,abs=0.1)


def test_travel_at_zero_distance_is_only_handoff():
    assert travel_minutes(USER,USER)==5


def test_eta_adds_prep_and_rounds_up():
    # about 10 km away: 30 min drive + 5 handoff + 10 prep
    restaurant=SimpleNamespace(lat=12.9716+10/111.195,lng=77.5946)
    assert eta_minutes(10,restaurant,USER) in (45,46)


def test_city_names():
    assert normalize_city(" bangalore ")=="Bengaluru"
    assert normalize_city("PUNE")=="Pune"
    with pytest.raises(ValueError):
        normalize_city("Paris")
