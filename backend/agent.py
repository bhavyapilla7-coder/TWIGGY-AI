import re
from backend.database import get_connection


def recommend_food(query: str):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # =====================================================
        # 1. FETCH RESTAURANTS
        # =====================================================

        cursor.execute("""
            SELECT
                r.id,
                r.name,
                r.city,
                r.cuisine,
                r.lat,
                r.lng,
                r.rating,
                r.open_hours,
                r.is_open,
                r.price_band,
                MIN(d.price) AS cheapest_dish_price
            FROM restaurants r
            LEFT JOIN dishes d
                ON r.id = d.restaurant_id
            GROUP BY r.id
        """)

        results = [dict(row) for row in cursor.fetchall()]

        # Only open restaurants
        results = [
            r for r in results
            if r["is_open"]
        ]

        query = query.lower().strip()

        # =====================================================
        # 2. VEGAN PREFERENCE
        # =====================================================

        if re.search(r"\bvegan\b", query):

            return {
                "message": (
                    "Vegan suitability cannot be verified from the "
                    "available dataset. Please confirm ingredients "
                    "and preparation with the restaurant."
                ),
                "results": []
            }

        # =====================================================
        # 3. VEGETARIAN / NON-VEGETARIAN PREFERENCE
        # =====================================================

        vegetarian_exclusions = [
            "no non-veg",
            "avoid non-veg",
            "without non-veg",
            "no non veg",
            "avoid non veg",
            "without non veg",
            "no non-vegetarian",
            "without non-vegetarian"
        ]

        if any(term in query for term in vegetarian_exclusions):

            cursor.execute("""
                SELECT DISTINCT restaurant_id
                FROM dishes
                WHERE veg_type = 'veg'
            """)

            suitable_ids = {
                row["restaurant_id"]
                for row in cursor.fetchall()
            }

            results = [
                r for r in results
                if r["id"] in suitable_ids
            ]

        elif any(term in query for term in [
            "non-vegetarian",
            "non vegetarian",
            "non-veg",
            "non veg"
        ]):

            cursor.execute("""
                SELECT DISTINCT restaurant_id
                FROM dishes
                WHERE veg_type = 'nonveg'
            """)

            suitable_ids = {
                row["restaurant_id"]
                for row in cursor.fetchall()
            }

            results = [
                r for r in results
                if r["id"] in suitable_ids
            ]

        elif any(term in query for term in [
            "vegetarian",
            "veg restaurants",
            "veg food"
        ]):

            cursor.execute("""
                SELECT DISTINCT restaurant_id
                FROM dishes
                WHERE veg_type = 'veg'
            """)

            suitable_ids = {
                row["restaurant_id"]
                for row in cursor.fetchall()
            }

            results = [
                r for r in results
                if r["id"] in suitable_ids
            ]

        # =====================================================
        # 4. BUDGET PREFERENCE
        # =====================================================

        budget_match = re.search(
            r'(?:under|below|within|budget(?:\s+of)?|₹|rs\.?)\s*(\d+)',
            query
        )

        if budget_match:

            budget = int(budget_match.group(1))

            cursor.execute("""
                SELECT DISTINCT restaurant_id
                FROM dishes
                WHERE price <= ?
            """, (budget,))

            affordable_ids = {
                row["restaurant_id"]
                for row in cursor.fetchall()
            }

            results = [
                r for r in results
                if r["id"] in affordable_ids
            ]

        # =====================================================
        # 5. CUISINE PREFERENCE
        # =====================================================

        cuisines = [
            "south indian",
            "north indian",
            "chinese",
            "desserts",
            "street food"
        ]

        selected_cuisine = None

        for cuisine in cuisines:

            if cuisine in query:
                selected_cuisine = cuisine
                break

        if selected_cuisine:

            results = [
                r for r in results
                if selected_cuisine in (r["cuisine"] or "").lower()
            ]

        elif re.search(r"\bindian\b", query):

            results = [
                r for r in results
                if "indian" in (r["cuisine"] or "").lower()
            ]

        # =====================================================
        # 6. CITY PREFERENCE
        # =====================================================

        city_aliases = {
            "bengaluru": ["bengaluru", "bangalore"],
            "bangalore": ["bengaluru", "bangalore"],
            "vizag": ["vizag", "visakhapatnam"],
            "visakhapatnam": ["vizag", "visakhapatnam"],
            "hyderabad": ["hyderabad"],
            "chennai": ["chennai"]
        }

        for city, aliases in city_aliases.items():

            if re.search(r"\b" + re.escape(city) + r"\b", query):

                results = [
                    r for r in results
                    if any(
                        alias in (r["city"] or "").lower()
                        for alias in aliases
                    )
                ]

                break

        # =====================================================
        # 7. RATING PREFERENCE
        # =====================================================

        rating_match = re.search(
            r'(?:above|over|greater than|at least|minimum|rating of|rated)'
            r'\s*(\d+(?:\.\d+)?)',
            query
        )

        if rating_match:

            minimum_rating = float(rating_match.group(1))

            results = [
                r for r in results
                if r["rating"] is not None
                and r["rating"] >= minimum_rating
            ]

        # =====================================================
        # 8. SORTING
        # =====================================================

        if any(word in query for word in [
            "cheapest",
            "lowest price",
            "affordable",
            "budget-friendly"
        ]):

            results.sort(
                key=lambda r: (
                    r["cheapest_dish_price"] is None,
                    r["cheapest_dish_price"]
                    if r["cheapest_dish_price"] is not None
                    else float("inf")
                )
            )

        else:

            results.sort(
                key=lambda r: (
                    r["rating"] is None,
                    -(r["rating"] or 0)
                )
            )

        # =====================================================
        # 9. EMPTY RESULTS
        # =====================================================

        if not results:

            return {
                "message": (
                    "Sorry! No restaurants match your preferences. "
                    "Try changing your filters."
                ),
                "results": []
            }

        return results

    finally:
        connection.close()