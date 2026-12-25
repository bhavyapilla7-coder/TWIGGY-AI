import re
import json

from backend.database import get_connection


def recommend_dishes(query: str):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            dishes.id,
            dishes.name,
            dishes.price,
            dishes.is_vegetarian,
            dishes.is_vegan,
            dishes.ingredients,
            dishes.allergens,
            dishes.restaurant_id,
            restaurants.name AS restaurant_name,
            restaurants.cuisine,
            restaurants.rating AS restaurant_rating
        FROM dishes
        JOIN restaurants
        ON dishes.restaurant_id = restaurants.id
    """)

    results = [dict(row) for row in cursor.fetchall()]
    connection.close()

    query = query.lower()

        # Allergy safety check
    allergy_keywords = [
        "allergy", "allergic", "peanut allergy",
        "milk allergy", "nut allergy",
        "gluten allergy", "dairy allergy"
    ]

    if any(word in query for word in allergy_keywords):
        return {
            "message": (
                "Your safety comes first! Our current menu "
                "does not have verified allergen information. "
                "Please contact the restaurant directly to "
                "confirm ingredients and cross-contact risks. "
                "Twiggy cannot confirm that any dish is safe."
            ),
            "results": []
        }

    # 1. Vegan filter
    if "vegan" in query:
        results = [
            dish for dish in results
            if dish["is_vegan"] == 1
        ]

    # 2. Ingredient filter
    ingredient_keywords = [
        "apple", "banana", "grapes", "paneer"
    ]

    for ingredient in ingredient_keywords:
        if ingredient in query:
            results = [
                dish for dish in results
                if ingredient in [
                    item.lower()
                    for item in json.loads(
                        dish["ingredients"] or "[]"
                    )
                ]
            ]
            break

        # 3. Cuisine filter
    if "indian" in query:
        results = [
            dish for dish in results
            if dish["cuisine"].lower() == "indian"
        ]

    elif "italian" in query:
        results = [
            dish for dish in results
            if dish["cuisine"].lower() == "italian"
        ]

    elif "healthy" in query:
        results = [
            dish for dish in results
            if dish["cuisine"].lower() == "healthy"
        ]

    # 4. Vegetarian intent: avoiding non-veg
    if any(term in query for term in [
        "don't want non-veg",
        "do not want non-veg",
        "no non-veg",
        "avoid non-veg",
        "without non-veg"
    ]):
        results = [
            dish for dish in results
            if dish["is_vegetarian"] == 1
        ]

    # 5. Non-vegetarian filter
    elif any(term in query for term in [
        "non-vegetarian", "non vegetarian",
        "non-veg", "non veg"
    ]):
        results = [
            dish for dish in results
            if dish["is_vegetarian"] == 0
        ]

    # 6. Vegetarian filter
    elif "vegetarian" in query or query == "veg":
        results = [
            dish for dish in results
            if dish["is_vegetarian"] == 1
        ]
        # 7. Budget filter
    budget_match = re.search(
        r'(?:under|below|within|budget(?:\s+of)?|₹|rs\.?)\s*(\d+)',
        query
    )

    if budget_match:
        budget = int(budget_match.group(1))
        results = [
            dish for dish in results
            if dish["price"] < budget
        ]
        
    # 7. Rating filter
    rating_match = re.search(
        r'(?:above|over|greater than)\s*(\d+(?:\.\d+)?)',
        query
    )

    if rating_match:
        minimum_rating = float(rating_match.group(1))
        results = [
            dish for dish in results
            if dish["restaurant_rating"] > minimum_rating
        ]

    # 8. Sort dishes
    if "cheapest" in query or "lowest price" in query:
      results.sort(key=lambda dish: dish["price"])

    elif "most expensive" in query or "highest price" in query:
       results.sort(
        key=lambda dish: dish["price"],
        reverse=True
    )

    else:
      results.sort(
        key=lambda dish: dish["restaurant_rating"],
        reverse=True
    )

        # 9. Convert JSON strings into lists
    for dish in results:

        for field in ["ingredients", "allergens"]:

            value = dish[field]

            if isinstance(value, str):
                value = json.loads(value or "[]")

            if isinstance(value, str):
                value = json.loads(value or "[]")

            dish[field] = value if isinstance(value, list) else []

        # Mark allergen information as unverified
        dish["allergen_information"] = (
            "Unavailable - not verified"
            if not dish["allergens"]
            else "Listed allergens: " + ", ".join(dish["allergens"])
        )

    # 10. Handle empty results
    if not results:
        return {
            "message": "Sorry! No verified dishes match your preferences.",
            "results": []
        }

    return results