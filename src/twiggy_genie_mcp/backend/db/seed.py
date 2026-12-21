import json
from pathlib import Path
from decimal import Decimal

from sqlalchemy import insert

from ..db.session import SessionLocal
from ..models import Restaurant,Dish


DATA_DIR = Path(__file__).resolve().parents[2] / "dataset" / "twiggy_genie_v1"

def load_json(filename:str):
    path=DATA_DIR / filename

    with path.open("r",encoding="utf-8") as file:
        data=json.load(file)

    if isinstance(data,list):
        return data

    if isinstance(data,dict):
        for key in ["restaurants","dishes","data","items"]:
            if key in data and isinstance(data[key],list):
                return data[key]

    raise ValueError(f"Unexpected strcuture in {filename}")


def seed_database():
    restaurants=load_json("restaurants.json")
    dishes=load_json("dishes.json")

    restaurant_rows=[
        {
            **item,
            "id":item["id"],
        }
        for item in restaurants
    ]

    dish_rows=[
        {
            **item,
            "price": Decimal(str(item["price"])),
            "allergens": item.get("allergens") or [],
        }
        for item in dishes
    ]

    with SessionLocal() as db:
        try:
            db.execute(
                insert(Restaurant),
                restaurant_rows
            )

            db.execute(
                insert(Dish),
                dish_rows
            )

            db.commit()

            print(f"Imported{len(restaurant_rows)} restaurants")
            print(f"Imported{len(dish_rows)} dishes")

        except Exception:
            db.rollback()
            raise

if __name__=="__main__":
    seed_database()