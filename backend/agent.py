import re
from backend.database import get_connection


def recommend_food(query: str):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM restaurants")

    results = [dict(row) for row in cursor.fetchall()]

    connection.close()

    query = query.lower()

    # 1. Vegan preference
    if "vegan" in query:
        results = [
            r for r in results
            if r["is_vegan"]
        ]

    # 2. Non-vegetarian preference
    elif "non-vegetarian" in query or "non vegetarian" in query:
        results = [
            r for r in results
            if not r["is_vegetarian"]
        ]

        # 3. Vegetarian preference
    elif any(term in query for term in [
        "don't want non-veg",
        "do not want non-veg",
        "no non-veg",
        "avoid non-veg",
        "without non-veg"
    ]):
        results = [
            r for r in results
            if r["is_vegetarian"]
        ]

    # 4. Non-vegetarian preference
    elif any(term in query for term in [
        "non-veg", "non veg"
    ]):
        results = [
            r for r in results
            if not r["is_vegetarian"]
        ]

    # 5. Vegetarian preference
    elif "vegetarian" in query or query == "veg":
        results = [
            r for r in results
            if r["is_vegetarian"]
        ]

    # 4. Budget preference
    budget_match = re.search(
        r'(?:under|below|within|budget(?:\s+of)?|₹|rs\.?)\s*(\d+)',
        query
    )

    if budget_match:
        budget = int(budget_match.group(1))

        results = [
            r for r in results
            if r["price"] <= budget
        ]

    # 5. Cuisine preference
    if "indian" in query:
        results = [
            r for r in results
            if r["cuisine"].lower() == "indian"
        ]

    elif "italian" in query:
        results = [
            r for r in results
            if r["cuisine"].lower() == "italian"
        ]

    elif "healthy" in query:
        results = [
            r for r in results
            if r["cuisine"].lower() == "healthy"
        ]

    # 6. Rating preference
    rating_match = re.search(
    r'(?:above|over|greater than|at least|minimum|rating of|rated)\s*(\d+(?:\.\d+)?)',
    query
)

    if rating_match:
        minimum_rating = float(rating_match.group(1))

        results = [
            r for r in results
            if r["rating"] >= minimum_rating
        ]

    # 7. Sort results
    if any(word in query for word in ["cheapest", "lowest price", "affordable", "budget-friendly"]):
       results.sort(key=lambda r: r["price"])

    elif any(word in query for word in ["most expensive", "highest price"]):
       results.sort(key=lambda r: r["price"], reverse=True)

    else:
       results.sort(
        key=lambda r: r["rating"],
        reverse=True
    )

    # 8. Handle empty results
    if not results:
        return {
            "message": "Sorry! No restaurants match your preferences. Try changing your budget or filters.",
            "results": []
        }

    return results