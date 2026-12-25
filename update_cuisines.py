
import json

from pathlib import Path
from sqlalchemy import update

from twiggy_genie_mcp.backend.db.session import SessionLocal
from twiggy_genie_mcp.backend.models.restaurant import Restaurant

DATA_FILE = Path(
    "src/twiggy_genie_mcp/dataset/twiggy_genie_v1/restaurants.json"
)

with DATA_FILE.open(encoding="utf-8") as f:
    restaurants = json.load(f)

with SessionLocal() as db:
    updated = 0

    for item in restaurants:
        result = db.execute(
            update(Restaurant)
            .where(Restaurant.id == item["id"])
            .values(cuisine=item["cuisine"])
        )
        updated += result.rowcount

    db.commit()

print(f"Updated {updated} restaurants.")
