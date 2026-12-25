from datetime import datetime,timedelta
from math import ceil

from ..core.config import settings
from ..models.order import Order,OrderEvent

ORDER_STATUSES=[
    "PLACED",
    "ACCEPTED",
    "PREPARING",
    "OUT_FOR_DELIVERY",
    "DELIVERED",
]


def order_schedule(order:Order)->dict[str,datetime]:
    """When the order reaches each status, counted from when it was placed."""
    minutes={
        "PLACED":0,
        "ACCEPTED":20/60,
        "PREPARING":45/60,
        "OUT_FOR_DELIVERY":order.prep_minutes,
        "DELIVERED":order.eta_minutes,
    }
    return {
        status:order.created_at+timedelta(minutes=value/settings.sim_time_scale)
        for status,value in minutes.items()
    }


def set_status(order:Order,status:str,at:datetime):
    order.status=status
    order.events.append(OrderEvent(status=status,at=at))


def sync_order_status(order:Order,now:datetime):
    """Moves the order to where it should be by now. It never moves backwards."""
    if order.status not in ORDER_STATUSES:
        return

    for status,at in order_schedule(order).items():
        is_ahead=ORDER_STATUSES.index(status)>ORDER_STATUSES.index(order.status)

        if is_ahead and at<=now:
            set_status(order,status,at)


def advance_order_status(order:Order,now:datetime)->bool:
    """Skips ahead one status, for demos. Returns False when there is no next one."""
    if order.status not in ORDER_STATUSES[:-1]:
        return False

    next_status=ORDER_STATUSES[ORDER_STATUSES.index(order.status)+1]
    set_status(order,next_status,now)
    return True


def minutes_remaining(order:Order,now:datetime)->int:
    if order.status in ("DELIVERED","CANCELLED"):
        return 0

    seconds=(order_schedule(order)["DELIVERED"]-now).total_seconds()
    return max(ceil(seconds/60),0)
