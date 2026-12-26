import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

DATA_FILE = BASE_DIR / "data" / "dishes.json"


with open(DATA_FILE, encoding="utf-8") as file:
    dishes = json.load(file)


# Group dishes by restaurant ID
menus = {}

for dish in dishes:

    restaurant_id = dish["restaurant_id"]

    if restaurant_id not in menus:
        menus[restaurant_id] = []

    menus[restaurant_id].append(dish)