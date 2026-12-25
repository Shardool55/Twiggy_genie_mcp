ORDER_STATUSES=[
    "PLACED",
    "ACCEPTED",
    "PREPARING",
    "OUT_FOR_DELIVERY",
    "DELIVERED",
]

def advance_order_status(order):
    if order.status not in ORDER_STATUSES:
        return order

    current_index=ORDER_STATUSES.index(order.status)

    if current_index<len(ORDER_STATUSES)-1:
        order.status=ORDER_STATUSES[current_index+1]

    return order