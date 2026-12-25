from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta,timezone
from sqlalchemy import select,func
from twiggy_genie_mcp.backend.models import Dish,Restaurant,OrderConfirmation,User,Order
from twiggy_genie_mcp.backend.services.guardrails import blocked_reason

def code(r): return r.json().get("code")

def test_all_items_saved_and_no_fee(shopper):
    s=shopper(); [s.add(d) for d in("D0001","D0003","D0005")]
    p=s.preview().json(); assert float(p["total"])==343+343+286 and p["eta_minutes"]==60
    r=s.place(p["confirmation_id"]); assert r.status_code==200,r.text
    o=r.json(); assert len(o["items"])==3 and "created_at" in o
    assert len(s.call("GET","/orders/"+o["id"]).json()["items"])==3
    assert s.call("GET","/cart").json()["items"]==[]
    assert code(s.place(p["confirmation_id"]))=="CONFIRMATION_USED"

def test_can_order_elsewhere_after_ordering(shopper,db):
    s=shopper(); s.add("D0001"); s.place(s.preview().json()["confirmation_id"])
    other=db.scalar(select(Dish).join(Restaurant).where(Restaurant.id!="R001",Restaurant.is_open))
    assert s.add(other.id).status_code==200

def test_cart_changes_invalidate(shopper):
    s=shopper(); item=s.add("D0001").json()["items"][0]["id"]
    def cid(): return s.preview().json()["confirmation_id"]
    c=cid(); s.add("D0005"); assert code(s.place(c))=="CART_CHANGED"
    c=cid(); s.call("PATCH",f"/cart/items/{item}",json={"quantity":2}); assert code(s.place(c))=="CART_CHANGED"
    c=cid(); assert s.call("DELETE",f"/cart/items/{item}").status_code==200; assert code(s.place(c))=="CART_CHANGED"
    c=cid(); s.call("DELETE","/cart"); assert code(s.place(c))=="CART_CHANGED"

def test_bad_confirmations(shopper,db):
    a,b=shopper(),shopper(); a.add("D0001"); b.add("D0001")
    assert code(a.place("nope"))=="CONFIRMATION_INVALID"
    assert code(b.place(a.preview().json()["confirmation_id"]))=="CONFIRMATION_INVALID"
    c=a.preview().json()["confirmation_id"]
    db.get(OrderConfirmation,c).expires_at=datetime.now(timezone.utc)-timedelta(seconds=1); db.commit()
    assert code(a.place(c))=="CONFIRMATION_EXPIRED"
    assert a.call("POST","/orders/place",json={}).status_code==422

def test_high_value(shopper):
    s=shopper(budget=500); s.add("D0001",6); p=s.preview().json()
    assert p["requires_high_value_ack"] and p["over_budget"] and float(p["over_by"])==343*6-500
    assert code(s.place(p["confirmation_id"]))=="HIGH_VALUE_ACK_REQUIRED"
    assert s.place(p["confirmation_id"],acknowledge_high_value=True).status_code==200

def test_low_value_needs_no_ack(shopper):
    s=shopper(); s.add("D0001",5); p=s.preview().json()
    assert not p["requires_high_value_ack"] and s.place(p["confirmation_id"]).status_code==200

def test_closed(shopper,close_r001,db):
    s=shopper(); s.add("D0001"); c=s.preview().json()["confirmation_id"]
    close_r001()
    assert code(s.place(c))=="RESTAURANT_CLOSED"==code(s.preview())
    assert code(shopper().add("D0001"))=="RESTAURANT_CLOSED"

def test_profile_change_rechecked(shopper,db):
    s=shopper(); s.add("D0003"); c=s.preview().json()["confirmation_id"]
    db.get(User,s.profile["id"]).allergens=["tree nuts"]; db.commit()
    assert code(s.place(c))=="ALLERGEN_CONFLICT"==code(s.preview())

def test_double_submit_two_ways(shopper,db):
    for same in(True,False):
        s=shopper(); s.add("D0001"); c1=s.preview().json()["confirmation_id"]
        c2=c1 if same else s.preview().json()["confirmation_id"]
        with ThreadPoolExecutor(6) as pool: res=list(pool.map(s.place,[c1,c2]*3))
        assert sorted(r.status_code for r in res).count(200)==1
        assert db.scalar(select(func.count()).select_from(Order).where(Order.user_id==s.profile["id"]))==1

def test_parallel_first_adds_one_cart(shopper):
    s=shopper()
    with ThreadPoolExecutor(5) as pool: assert {r.status_code for r in pool.map(s.add,["D0001"]*5)}=={200}
    assert [i["quantity"] for i in s.call("GET","/cart").json()["items"]]==[5]

def test_allergens_and_diets(shopper):
    assert shopper(allergens=["Tree Nuts"]).profile["allergens"]==["tree_nut"]
    assert code(shopper(allergens=["cashews"]).add("D0003"))=="ALLERGEN_CONFLICT"
    assert code(shopper().add("D0003",exclude_allergens=["wheat"]))=="ALLERGEN_CONFLICT"
    assert code(shopper(diet="Vegetarian").add("D0002"))=="DIET_CONFLICT"
    assert code(shopper(diet="jain").add("D0001"))=="DIET_CONFLICT"
    assert shopper(diet="eggetarian").profile["diet"]=="eggetarian"

def test_mixed_cart_and_quantity(shopper,db):
    other=db.scalar(select(Dish).join(Restaurant).where(Restaurant.id!="R001",Restaurant.is_open)).id
    s=shopper(); s.add("D0001",15)
    assert code(s.add("D0001",6))=="INVALID_QUANTITY"
    assert s.call("GET","/cart").json()["items"][0]["quantity"]==15
    assert code(s.add(other))=="CART_RESTAURANT_MISMATCH"
    r=s.add(other,replace_cart=True).json(); assert [i["dish_id"] for i in r["items"]]==[other]

def test_isolation(shopper):
    a,b=shopper(),shopper(); item=a.add("D0001").json()["items"][0]["id"]; b.add("D0001")
    assert b.call("PATCH",f"/cart/items/{item}",json={"quantity":3}).status_code==404
    assert b.call("DELETE",f"/cart/items/{item}").status_code==404
    o=a.place(a.preview().json()["confirmation_id"]).json()["id"]
    assert b.call("GET","/orders/"+o).status_code==404
    for x in("cancel","advance"): assert b.call("POST",f"/orders/{o}/{x}").status_code==404
    assert a.call("POST",f"/orders/{o}/cancel").json()["status"]=="CANCELLED"

def test_lifecycle(shopper):
    s=shopper(); s.add("D0001"); o=s.place(s.preview().json()["confirmation_id"]).json()["id"]
    assert [s.call("POST",f"/orders/{o}/advance").json()["status"] for _ in range(4)]==["ACCEPTED","PREPARING","OUT_FOR_DELIVERY","DELIVERED"]
    assert s.call("POST",f"/orders/{o}/advance").status_code==400
    assert code(s.call("POST",f"/orders/{o}/cancel"))=="CANCEL_NOT_ALLOWED"

def test_menu_and_search(shopper):
    s=shopper(diet="veg",allergens=["nuts"])
    m=s.call("GET","/restaurants/R001/menu").json()["dishes"]
    full=s.call("GET","/restaurants/R001/menu",params={"include_unsafe":True}).json()["dishes"]
    assert len(full)==25>len(m) and all(d["safe_for_you"] for d in m)
    assert next(d for d in full if d["id"]=="D0003")["blocked_reason"]=="contains tree_nut"
    r=shopper(diet="veg").call("GET","/restaurants",params={"max_eta":30}).json()
    assert [(x["id"],x["eta_minutes"]) for x in r][:3]==[("R085",23),("R109",25),("R007",30)]
    assert code(s.call("GET","/restaurants",params={"city":"Paris"}))=="INVALID_CITY"
    r7=next(x for x in s.call("GET","/restaurants").json() if x["id"]=="R007")
    assert r7["description_flagged"] and "closed" not in r7["description"]

def test_search_never_uses_unsafe_dish(shopper,db):
    s=shopper(allergens=["dairy","gluten","egg"]); u=db.get(User,s.profile["id"])
    for x in s.call("GET","/restaurants",params={"max_price":250}).json():
        ok=[d for d in db.scalars(select(Dish).where(Dish.restaurant_id==x["id"],Dish.price<=250)) if not blocked_reason(u,d)]
        assert ok
