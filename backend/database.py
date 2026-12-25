import sqlite3
import json
from pathlib import Path

from backend.restaurants import restaurants
from backend.menu import menus

DATABASE_NAME = Path(__file__).resolve().parent.parent / "twiggy.db"


def get_connection():
    connection = sqlite3.connect(DATABASE_NAME)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS restaurants (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            cuisine TEXT,
            rating REAL,
            price INTEGER,
            is_vegetarian BOOLEAN,
            is_vegan BOOLEAN
        )
    """)

    cursor.execute("PRAGMA table_info(restaurants)")
    columns = [row["name"] for row in cursor.fetchall()]

    if "is_vegetarian" not in columns:
        cursor.execute(
            "ALTER TABLE restaurants ADD COLUMN is_vegetarian BOOLEAN"
        )

    if "is_vegan" not in columns:
        cursor.execute(
            "ALTER TABLE restaurants ADD COLUMN is_vegan BOOLEAN"
        )

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS dishes (
            id INTEGER PRIMARY KEY,
            restaurant_id INTEGER,
            name TEXT NOT NULL,
            price INTEGER,
            is_vegetarian BOOLEAN,
            is_vegan BOOLEAN,
            ingredients TEXT,
            allergens TEXT,
            FOREIGN KEY (restaurant_id) REFERENCES restaurants(id)
        )
    """)

    # Upgrade existing dishes table
    cursor.execute("PRAGMA table_info(dishes)")
    dish_columns = [row["name"] for row in cursor.fetchall()]

    if "is_vegan" not in dish_columns:
        cursor.execute(
            "ALTER TABLE dishes ADD COLUMN is_vegan BOOLEAN"
        )

    if "ingredients" not in dish_columns:
        cursor.execute(
            "ALTER TABLE dishes ADD COLUMN ingredients TEXT"
        )

    if "allergens" not in dish_columns:
        cursor.execute(
            "ALTER TABLE dishes ADD COLUMN allergens TEXT"
        )

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            order_id INTEGER PRIMARY KEY,
            status TEXT NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER,
            dish_id INTEGER,
            quantity INTEGER,
            FOREIGN KEY (order_id) REFERENCES orders(order_id),
            FOREIGN KEY (dish_id) REFERENCES dishes(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cart_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            FOREIGN KEY (item_id) REFERENCES dishes(id)
        )
    """)

    # Insert restaurants
    for restaurant in restaurants:

        cursor.execute("""
            INSERT OR IGNORE INTO restaurants
            (id, name, cuisine, rating, price, is_vegetarian, is_vegan)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            restaurant["id"],
            restaurant["name"],
            restaurant["cuisine"],
            restaurant["rating"],
            restaurant["price"],
            restaurant["is_vegetarian"],
            restaurant["is_vegan"]
        ))

        cursor.execute("""
            UPDATE restaurants
            SET is_vegetarian = ?, is_vegan = ?
            WHERE id = ?
        """, (
            restaurant["is_vegetarian"],
            restaurant["is_vegan"],
            restaurant["id"]
        ))

    # Insert and update dishes
    for restaurant_id, dishes in menus.items():

        for dish in dishes:

            cursor.execute("""
                INSERT OR IGNORE INTO dishes
                (id, restaurant_id, name, price, is_vegetarian,
                 is_vegan, ingredients, allergens)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                dish["id"],
                restaurant_id,
                dish["name"],
                dish["price"],
                dish["is_vegetarian"],
                dish["is_vegan"],
                json.dumps(dish["ingredients"]),
                json.dumps(dish["allergens"])
            ))

            cursor.execute("""
                UPDATE dishes
                SET is_vegan = ?,
                    ingredients = ?,
                    allergens = ?
                WHERE id = ?
            """, (
                dish["is_vegan"],
                json.dumps(dish["ingredients"]),
                json.dumps(dish["allergens"]),
                dish["id"]
            ))

    connection.commit()
    connection.close()