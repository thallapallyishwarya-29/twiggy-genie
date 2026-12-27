
import json
from pathlib import Path

# Locate the dataset folder
BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"

# Load restaurant data
with open(DATA_DIR / "restaurants.json", "r", encoding="utf-8") as file:
    restaurants = json.load(file)

# Load dish data
with open(DATA_DIR / "dishes.json", "r", encoding="utf-8") as file:
    dishes = json.load(file)


def get_all_restaurants():
    return restaurants


def get_all_dishes():
    return dishes


def get_restaurant_by_id(restaurant_id):
    return next(
        (r for r in restaurants if r["id"] == restaurant_id),
        None
    )


def get_dishes_by_restaurant(restaurant_id):
    return [
        dish for dish in dishes
        if dish["restaurant_id"] == restaurant_id
    ]


print(f"Loaded {len(restaurants)} restaurants")
print(f"Loaded {len(dishes)} dishes")
