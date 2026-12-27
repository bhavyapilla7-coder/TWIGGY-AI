import sqlite3
import json
from pathlib import Path


# Database location
BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE_NAME = BASE_DIR / "twiggy_official.db"

DATA_DIR = BASE_DIR / "data"


def get_connection():

    connection = sqlite3.connect(DATABASE_NAME)

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database():

    # Load official datasets
    with open(DATA_DIR / "restaurants.json", encoding="utf-8") as file:
        restaurants = json.load(file)

    with open(DATA_DIR / "dishes.json", encoding="utf-8") as file:
        dishes = json.load(file)

    connection = get_connection()
    cursor = connection.cursor()

    try:

        # RESTAURANTS TABLE
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS restaurants (

                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                city TEXT,
                cuisine TEXT,
                description TEXT,
                lat REAL,
                lng REAL,
                rating REAL,
                open_hours TEXT,
                is_open BOOLEAN,
                price_band INTEGER

            )
        """)

        # DISHES TABLE
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS dishes (

                id TEXT PRIMARY KEY,
                restaurant_id TEXT NOT NULL,
                name TEXT NOT NULL,
                veg_type TEXT,
                jain_friendly BOOLEAN,
                spice_level INTEGER,
                allergens TEXT,
                price REAL,
                prep_minutes INTEGER,
                rating REAL,
                vegan_verified INTEGER DEFAULT NULL,

                FOREIGN KEY (restaurant_id)
                REFERENCES restaurants(id)

            )
        """)

        # Ensure vegan_verified exists in older databases
        columns = [
            row["name"]
            for row in cursor.execute(
                "PRAGMA table_info(dishes)"
            ).fetchall()
        ]

        if "vegan_verified" not in columns:

            cursor.execute("""
                ALTER TABLE dishes
                ADD COLUMN vegan_verified INTEGER DEFAULT NULL
            """)

        # ORDERS TABLE
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS orders (

                order_id INTEGER PRIMARY KEY AUTOINCREMENT,
                status TEXT NOT NULL

            )
        """)

        # ORDER ITEMS TABLE
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS order_items (

                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER,
                dish_id TEXT,
                quantity INTEGER,

                FOREIGN KEY (order_id)
                REFERENCES orders(order_id),

                FOREIGN KEY (dish_id)
                REFERENCES dishes(id)

            )
        """)

        # CART ITEMS TABLE
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cart_items (

                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id TEXT NOT NULL,
                quantity INTEGER NOT NULL,

                FOREIGN KEY (item_id)
                REFERENCES dishes(id)

            )
        """)

                # USERS TABLE
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                token_hash TEXT NOT NULL UNIQUE,
                diet TEXT NOT NULL,
                allergens TEXT NOT NULL DEFAULT '[]',
                city TEXT NOT NULL,
                budget REAL NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        # MIGRATE EXISTING ORDERS TABLE
        order_columns = [
            row["name"]
            for row in cursor.execute(
                "PRAGMA table_info(orders)"
            ).fetchall()
        ]

        if "user_id" not in order_columns:
            cursor.execute("""
                ALTER TABLE orders
                ADD COLUMN user_id TEXT REFERENCES users(user_id)
            """)

        # MIGRATE EXISTING CART TABLE
        cart_columns = [
            row["name"]
            for row in cursor.execute(
                "PRAGMA table_info(cart_items)"
            ).fetchall()
        ]

        if "user_id" not in cart_columns:
            cursor.execute("""
                ALTER TABLE cart_items
                ADD COLUMN user_id TEXT REFERENCES users(user_id)
            """)

        # INDEXES FOR USER-SCOPED DATA
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_orders_user
            ON orders(user_id)
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_cart_user
            ON cart_items(user_id)
        """)

        # ORDER PREVIEWS TABLE
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS order_previews (
                confirmation_id TEXT PRIMARY KEY,
                user_id TEXT NOT NULL,
                cart_snapshot TEXT NOT NULL,
                total REAL NOT NULL,
                expires_at TEXT NOT NULL,
                used_at TEXT DEFAULT NULL,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)

        # INSERT OFFICIAL RESTAURANTS
        for restaurant in restaurants:

            cursor.execute("""
                INSERT OR IGNORE INTO restaurants (
                    id,
                    name,
                    city,
                    cuisine,
                    description,
                    lat,
                    lng,
                    rating,
                    open_hours,
                    is_open,
                    price_band
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                restaurant["id"],
                restaurant["name"],
                restaurant["city"],
                restaurant["cuisine"],
                restaurant["description"],
                restaurant["lat"],
                restaurant["lng"],
                restaurant["rating"],
                restaurant["open_hours"],
                restaurant["is_open"],
                restaurant["price_band"]
            ))

        # INSERT OFFICIAL DISHES
        # vegan_verified is intentionally excluded.
        # New dishes receive NULL (unverified) by default.
        for dish in dishes:

            cursor.execute("""
                INSERT OR IGNORE INTO dishes (
                    id,
                    restaurant_id,
                    name,
                    veg_type,
                    jain_friendly,
                    spice_level,
                    allergens,
                    price,
                    prep_minutes,
                    rating
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                dish["id"],
                dish["restaurant_id"],
                dish["name"],
                dish["veg_type"],
                dish["jain_friendly"],
                dish["spice_level"],
                json.dumps(dish["allergens"]),
                dish["price"],
                dish["prep_minutes"],
                dish["rating"]
            ))

        connection.commit()

        print("Twiggy official database initialized!")

    except Exception:

        connection.rollback()
        raise

    finally:

        connection.close()