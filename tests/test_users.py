import pytest
from sqlalchemy import select

from twiggy_genie_mcp.backend.models import User


@pytest.mark.parametrize("diet",["veg","jain","eggetarian","nonveg"])
def test_eval_token_works_for_every_diet(api,diet):
    body={"diet":diet,"allergens":["Peanuts"],"city":"Bangalore","budget":500}
    tokens=[api.post("/api/eval/token",json=body).json() for _ in range(2)]
    assert list(tokens[0])==["token"]

    users=[
        api.get("/api/auth/me",headers={"Authorization":f"Bearer {t['token']}"}).json()
        for t in tokens
    ]
    assert users[0]["id"]!=users[1]["id"]
    assert users[0]["diet"]==diet
    assert users[0]["allergens"]==["peanut"]
    assert users[0]["city"]=="Bengaluru"
    assert float(users[0]["budget"])==500


def test_eval_token_rejects_a_bad_profile(api):
    good={"diet":"veg","allergens":[],"city":"Pune","budget":500}
    for bad in ({"diet":"keto"},{"diet":None},{"city":"Paris"},{"budget":-1}):
        assert api.post("/api/eval/token",json=good|bad).status_code==422


def test_same_email_cannot_register_twice(shopper,api):
    user=shopper()
    response=api.post("/api/auth/register",json={
        "name":"Test","email":user.profile["email"].upper(),"password":"password1",
        "city":"Pune","address":"Home",
    })
    assert response.status_code==409


def test_profile_edit_changes_only_what_was_sent(shopper):
    user=shopper(diet="veg",budget=700)
    after=user.call("PATCH","/auth/me",json={"allergens":["cashews"]}).json()
    assert after==user.profile|{"allergens":["tree_nut"]}

    #an empty list clears the allergens
    assert user.call("PATCH","/auth/me",json={"allergens":[]}).json()["allergens"]==[]


def test_new_diet_applies_at_once(shopper):
    user=shopper()
    user.add("D0002")
    user.call("PATCH","/auth/me",json={"diet":"vegetarian"})
    assert user.preview().json()["code"]=="DIET_CONFLICT"


def test_changing_city_moves_the_coordinates(shopper,db):
    user=shopper()
    response=user.call("PATCH","/auth/me",json={"city":"Pune"})
    assert response.json()["code"]=="ADDRESS_REQUIRED"

    body={"city":"Pune","address":"FC Road"}
    assert user.call("PATCH","/auth/me",json=body).json()["city"]=="Pune"
    saved=db.scalar(select(User).where(User.id==user.profile["id"]))
    assert (saved.lat,saved.lng)==(18.5204,73.8567)


def test_profile_needs_login(api):
    assert api.get("/api/auth/me").status_code==401
    assert api.patch("/api/auth/me",json={"name":"Someone"}).status_code==401
