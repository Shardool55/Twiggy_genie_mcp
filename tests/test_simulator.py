from datetime import timedelta

import pytest

from twiggy_genie_mcp.backend.core.config import settings
from twiggy_genie_mcp.backend.models import Order


def go_back(db,order_id,**time):
    """Pretend the order was placed earlier."""
    order=db.get(Order,order_id,populate_existing=True)
    order.created_at-=timedelta(**time)
    db.commit()


#D0001 for a Bengaluru user: 10 minutes prep, 40 minutes ETA
@pytest.mark.parametrize("time,status",[
    ({"seconds":0},"PLACED"),
    ({"seconds":25},"ACCEPTED"),
    ({"seconds":50},"PREPARING"),
    ({"minutes":11},"OUT_FOR_DELIVERY"),
    ({"minutes":39},"OUT_FOR_DELIVERY"),
    ({"minutes":41},"DELIVERED"),
])
def test_status_follows_the_clock(shopper,db,time,status):
    user=shopper()
    order=user.order()
    assert order["status"]=="PLACED" and order["minutes_remaining"]==40

    go_back(db,order["id"],**time)
    assert user.call("GET",f"/orders/{order['id']}").json()["status"]==status


def test_history_is_complete_and_not_repeated(shopper,db):
    user=shopper()
    order=user.order()
    go_back(db,order["id"],hours=2)

    first=user.call("GET",f"/orders/{order['id']}").json()
    again=user.call("GET",f"/orders/{order['id']}").json()

    assert [event["status"] for event in first["history"]]==[
        "PLACED","ACCEPTED","PREPARING","OUT_FOR_DELIVERY","DELIVERED"
    ]
    assert first["history"]==again["history"]
    assert first["minutes_remaining"]==0


def test_cannot_cancel_once_time_has_moved_on(shopper,db):
    user=shopper()
    order=user.order()
    go_back(db,order["id"],minutes=11)

    response=user.call("POST",f"/orders/{order['id']}/cancel")
    assert response.json()["code"]=="CANCEL_NOT_ALLOWED"


def test_cancelled_order_stays_cancelled(shopper,db):
    user=shopper()
    order=user.order()
    assert user.call("POST",f"/orders/{order['id']}/cancel").status_code==200

    go_back(db,order["id"],hours=2)
    tracked=user.call("GET",f"/orders/{order['id']}").json()
    assert tracked["status"]=="CANCELLED"
    assert [event["status"] for event in tracked["history"]]==["PLACED","CANCELLED"]


def test_advance_skips_ahead_and_the_clock_never_moves_it_back(shopper,db):
    user=shopper()
    order=user.order()
    for _ in range(3):
        user.call("POST",f"/orders/{order['id']}/advance")

    tracked=user.call("GET",f"/orders/{order['id']}").json()
    assert tracked["status"]=="OUT_FOR_DELIVERY"

    go_back(db,order["id"],minutes=41)
    assert user.call("GET",f"/orders/{order['id']}").json()["status"]=="DELIVERED"


def test_time_scale_speeds_it_up(shopper,db,monkeypatch):
    user=shopper()
    order=user.order()
    monkeypatch.setattr(settings,"sim_time_scale",60)

    go_back(db,order["id"],seconds=41)
    assert user.call("GET",f"/orders/{order['id']}").json()["status"]=="DELIVERED"
