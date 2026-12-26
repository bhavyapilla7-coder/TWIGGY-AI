import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

DATA_FILE = BASE_DIR / "data" / "restaurants.json"


with open(DATA_FILE, encoding="utf-8") as file:
    restaurants = json.load(file)