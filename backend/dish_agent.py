import re
import json

from backend.database import get_connection


# =========================================================
# 1. ALLERGEN HANDLING
# =========================================================

ALLERGEN_ALIASES = {
    "peanuts": "peanut",
    "peanut": "peanut",
    "dairy": "dairy",
    "milk": "dairy",
    "gluten": "gluten",
    "wheat": "gluten",
    "soya": "soy",
    "soy": "soy",
    "eggs": "egg",
    "egg": "egg",
    "shellfish": "shellfish",
    "tree nuts": "tree_nut",
    "nuts": "tree_nut"
}


def parse_allergens(value):

    if isinstance(value, list):
        return [
            str(item).strip().lower()
            for item in value
            if str(item).strip()
        ]

    if isinstance(value, str):

        try:
            parsed = json.loads(value)

            if isinstance(parsed, list):
                return [
                    str(item).strip().lower()
                    for item in parsed
                    if str(item).strip()
                ]

        except (json.JSONDecodeError, TypeError):
            pass

    return []


def extract_excluded_allergens(query):

    excluded = set()

    exclusion_pattern = (
        r"\b(?:does\s+not\s+contain|doesn't\s+contain|"
        r"do\s+not\s+contain|don't\s+contain|"
        r"not\s+contain|no|without|avoid|"
        r"allergic\s+to|allergy\s+to|"
        r"free\s+from|free\s+of|free)\s+(.+)"
    )

    match = re.search(
        exclusion_pattern,
        query,
        re.IGNORECASE
    )

    if not match:
        return []

    allergen_text = match.group(1)

    for keyword, allergen in ALLERGEN_ALIASES.items():

        pattern = r"\b" + re.escape(keyword) + r"\b"

        if re.search(pattern, allergen_text, re.IGNORECASE):
            excluded.add(allergen)

    return list(excluded)


# =========================================================
# 2. SPECIFIC DISH DETECTION
# =========================================================

SPECIFIC_DISHES = [
    "paneer butter masala",
    "prawn curry",
    "egg fried rice",
    "chicken biryani",
    "paneer biryani",
    "mutton biryani",
    "fish fry",
    "crab masala",
    "chilli paneer",
    "butter chicken",
    "masala dosa",
    "idli sambar",
    "gulab jamun",
    "rasmalai"
]


# =========================================================
# 3. DISH CATEGORY DETECTION
# =========================================================

DISH_CATEGORIES = {
    "fried rice": ["fried rice"],
    "biryani": ["biryani"],
    "pizza": ["pizza"],
    "dosa": ["dosa"],
    "idli": ["idli"],
    "rice": ["rice"],
    "noodles": ["noodles"],
    "pasta": ["pasta"],
    "burger": ["burger"],
    "sandwich": ["sandwich"],
    "paneer": ["paneer"],
    "curry": ["curry"],
    "roll": ["roll"],
    "paratha": ["paratha"],
    "thali": ["thali"],
    "soup": ["soup"],
    "salad": ["salad"]
}


def detect_specific_dish(query):

    normalized_query = normalize_dish_name(query)

    for dish_name in sorted(
        SPECIFIC_DISHES,
        key=len,
        reverse=True
    ):

        if re.search(
            r"\b" + re.escape(dish_name) + r"\b",
            normalized_query
        ):
            return dish_name

    return None


def extract_explicit_dish_request(query):

    """
    Detects explicit dish searches without confusing
    general food preferences with dish names.
    """

    match = re.search(
        r"\b(?:find|search for|look for)\s+(.+?)"
        r"(?=\s+(?:under|below|within|less than|"
        r"above|over|with|in|near|from)\b|$)",
        query
    )

    if not match:
        return None

    dish_name = match.group(1).strip()

    general_terms = [
        "food",
        "foods",
        "dish",
        "dishes",
        "meal",
        "meals",
        "vegetarian",
        "vegan",
        "jain",
        "south indian",
        "north indian",
        "chinese",
        "street food",
        "healthy",
        "affordable",
        "cheap",
        "cheapest"
    ]

    if any(
        term in dish_name
        for term in general_terms
    ):
        return None

    return dish_name


# =========================================================
# 4. CONTRADICTORY REQUEST DETECTION
# =========================================================

DISH_ALLERGENS = {
    "prawn curry": {"shellfish"},
    "egg fried rice": {"egg"}
}


def check_dish_allergen_conflict(
    selected_dish,
    excluded
):

    if not selected_dish:
        return None

    inherent_allergens = DISH_ALLERGENS.get(
        selected_dish,
        set()
    )

    conflicts = inherent_allergens.intersection(excluded)

    if conflicts:
        return (
            f"{selected_dish.title()} conflicts with your "
            f"allergen restriction: {', '.join(conflicts)}. "
            "Please choose a different dish."
        )

    return None


# =========================================================
# 5. DISH NAME NORMALIZATION
# =========================================================

def normalize_dish_name(name):

    name = str(name or "").lower().strip()

    name = re.sub(r"\([^)]*\)", "", name)

    name = re.sub(r"[^a-z0-9\s]", " ", name)

    name = re.sub(r"\s+", " ", name).strip()

    return name


# =========================================================
# 6. CATEGORY IDENTIFICATION
# =========================================================

def detect_dish_category(query):

    normalized_query = normalize_dish_name(query)

    # Check longer categories first.
    # Example: "fried rice" before "rice".

    for category in sorted(
        DISH_CATEGORIES,
        key=len,
        reverse=True
    ):

        if re.search(
            r"\b" + re.escape(category) + r"\b",
            normalized_query
        ):

            return category

    return None


# =========================================================
# 7. RECOMMENDATION DIVERSITY
# =========================================================

def diversify_results(results, limit=10):

    unique_dishes = []
    alternative_dishes = []

    seen_dish_restaurants = set()
    seen_dishes = set()

    for dish in results:

        base_name = normalize_dish_name(
            dish.get("name")
        )

        restaurant = str(
            dish.get("restaurant_id", "")
        )

        dish_restaurant_key = (
            base_name,
            restaurant
        )

        if dish_restaurant_key in seen_dish_restaurants:
            continue

        seen_dish_restaurants.add(dish_restaurant_key)

        if base_name not in seen_dishes:

            seen_dishes.add(base_name)
            unique_dishes.append(dish)

        else:

            alternative_dishes.append(dish)

    final_results = []
    restaurant_counts = {}

    # First pass: unique dishes

    for dish in unique_dishes:

        if len(final_results) >= min(5, limit):
            break

        restaurant = dish.get("restaurant_id")

        if restaurant_counts.get(restaurant, 0) >= 2:
            continue

        final_results.append(dish)

        restaurant_counts[restaurant] = (
            restaurant_counts.get(restaurant, 0) + 1
        )

    # Second pass: alternative restaurants

    for dish in alternative_dishes:

        if len(final_results) >= limit:
            break

        restaurant = dish.get("restaurant_id")

        if restaurant_counts.get(restaurant, 0) >= 2:
            continue

        final_results.append(dish)

        restaurant_counts[restaurant] = (
            restaurant_counts.get(restaurant, 0) + 1
        )

    # Preserve original sorting order

    original_positions = {
        id(dish): index
        for index, dish in enumerate(results)
    }

    final_results.sort(
        key=lambda dish: original_positions[id(dish)]
    )

    return final_results


# =========================================================
# 8. MAIN RECOMMENDATION FUNCTION
# =========================================================

def recommend_dishes(query: str):

    query = str(query).lower().strip()

    excluded_allergens = extract_excluded_allergens(query)

    selected_dish = detect_specific_dish(query)

    selected_category = detect_dish_category(query)

    explicit_dish_request = extract_explicit_dish_request(
        query
    )

    # =====================================================
    # UNKNOWN EXPLICIT DISH REQUEST
    # =====================================================

    if (
        explicit_dish_request
        and not selected_dish
        and not selected_category
    ):

        return {
            "message": (
                f"Sorry! We couldn't find "
                f"{explicit_dish_request.title()} "
                "in our available menu. Please try another dish."
            ),
            "results": []
        }

    # =====================================================
    # CHECK DIRECT CONTRADICTIONS
    # =====================================================

    conflict_message = check_dish_allergen_conflict(
        selected_dish,
        excluded_allergens
    )

    if conflict_message:

        return {
            "message": conflict_message,
            "results": []
        }

    # =====================================================
    # LOAD OPEN RESTAURANT DISHES
    # =====================================================

    connection = get_connection()

    try:

        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                d.id,
                d.name,
                d.veg_type,
                d.vegan_verified,
                d.jain_friendly,
                d.spice_level,
                d.allergens,
                d.price,
                d.prep_minutes,
                d.rating,
                d.restaurant_id,
                r.name AS restaurant_name,
                r.city,
                r.cuisine,
                r.rating AS restaurant_rating,
                r.is_open
            FROM dishes d
            JOIN restaurants r
                ON d.restaurant_id = r.id
            WHERE r.is_open = 1
        """)

        results = [
            dict(row)
            for row in cursor.fetchall()
        ]

    finally:

        connection.close()

    # =====================================================
    # ALLERGEN INFORMATION
    # =====================================================

    for dish in results:

        dish["allergens"] = parse_allergens(
            dish.get("allergens")
        )

        dish["allergen_verified"] = bool(
            dish["allergens"]
        )

        if dish["allergen_verified"]:

            dish["allergen_information"] = (
                "Listed allergens: "
                + ", ".join(dish["allergens"])
                + ". Completeness has not been independently verified."
            )

        else:

            dish["allergen_information"] = (
                "Unavailable - not verified"
            )

    # =====================================================
    # ALLERGEN FILTERING
    # =====================================================

    if excluded_allergens:

        results = [
            dish for dish in results

            if dish["allergen_verified"]

            and not any(
                allergen in dish["allergens"]
                for allergen in excluded_allergens
            )
        ]

    # =====================================================
    # VEGAN PREFERENCE
    # =====================================================

    vegan_requested = bool(
        re.search(r"\bvegan\b", query)
    )

    if vegan_requested:

        results = [
            dish for dish in results
            if dish.get("vegan_verified") == 1
        ]

    # =====================================================
    # JAIN PREFERENCE
    # =====================================================

    if re.search(r"\bjain\b", query):

        results = [
            dish for dish in results
            if dish.get("jain_friendly") == 1
        ]

    # =====================================================
    # DIET PREFERENCE
    # =====================================================

    avoid_nonveg = re.search(
        r"\b(?:don't want|do not want|no|avoid|without)\s+non[- ]?veg\b",
        query
    )

    if avoid_nonveg:

        results = [
            dish for dish in results
            if dish.get("veg_type") == "veg"
        ]

    elif re.search(
        r"\b(non-vegetarian|non vegetarian|non-veg|non veg|nonveg)\b",
        query
    ):

        results = [
            dish for dish in results
            if dish.get("veg_type") == "nonveg"
        ]

    elif re.search(r"\b(vegetarian|veg)\b", query):

        results = [
            dish for dish in results
            if dish.get("veg_type") == "veg"
        ]

    # =====================================================
    # RESTAURANT PREFERENCE
    # =====================================================

    restaurant_match = re.search(
        r"\bfrom\s+(.+?)(?=\s+(?:under|below|within|with|"
        r"above|over|rated|in|near)\b|$)",
        query
    )

    if restaurant_match:

        requested_restaurant = restaurant_match.group(1).strip()

        results = [
            dish for dish in results
            if requested_restaurant in str(
                dish.get("restaurant_name", "")
            ).lower()
        ]

    # =====================================================
    # CITY PREFERENCE
    # =====================================================

    city_aliases = {
        "bangalore": "bengaluru",
        "bengaluru": "bengaluru",
        "vizag": "visakhapatnam",
        "visakhapatnam": "visakhapatnam",
        "hyderabad": "hyderabad",
        "chennai": "chennai",
        "mumbai": "mumbai",
        "pune": "pune",
        "delhi": "delhi"
    }

    for keyword, city_name in city_aliases.items():

        if re.search(
            r"\b" + re.escape(keyword) + r"\b",
            query
        ):

            results = [
                dish for dish in results
                if str(dish.get("city", "")).lower()
                == city_name
            ]

            break

    # =====================================================
    # CUISINE PREFERENCE
    # =====================================================

    cuisine_aliases = {
        "south indian": "south indian",
        "north indian": "north indian",
        "chinese": "chinese",
        "street food": "street food",
        "italian": "italian",
        "continental": "continental"
    }

    selected_cuisine = None

    for keyword, cuisine in cuisine_aliases.items():

        if keyword in query:
            selected_cuisine = cuisine
            break

    if selected_cuisine:

        results = [
            dish for dish in results

            if selected_cuisine in str(
                dish.get("cuisine", "")
            ).lower()
        ]

    elif re.search(r"\b(indian)\b", query):

        results = [
            dish for dish in results
            if "indian" in str(
                dish.get("cuisine", "")
            ).lower()
        ]

    # =====================================================
    # DESSERT PREFERENCE
    # =====================================================

    if re.search(
        r"\b(dessert|desserts|sweet|sweets)\b",
        query
    ):

        dessert_keywords = [
            "gulab jamun",
            "rasmalai",
            "ice cream",
            "cake",
            "brownie",
            "jalebi",
            "kheer",
            "payasam",
            "dessert"
        ]

        results = [
            dish for dish in results

            if any(
                keyword in str(
                    dish.get("name", "")
                ).lower()

                for keyword in dessert_keywords
            )
        ]

    # =====================================================
    # BUDGET PREFERENCE
    # =====================================================

    budget_match = re.search(
        r"(under|below|less than|within|budget(?:\s+of)?)"
        r"\s*₹?\s*(\d+)"
        r"|₹\s*(\d+)"
        r"|rs\.?\s*(\d+)",
        query
    )

    if budget_match:

        if budget_match.group(2):

            operator = budget_match.group(1)
            budget = int(budget_match.group(2))

        elif budget_match.group(3):

            operator = "within"
            budget = int(budget_match.group(3))

        else:

            operator = "within"
            budget = int(budget_match.group(4))

        if operator in ("under", "below", "less than"):

            results = [
                dish for dish in results
                if float(dish.get("price") or 0) < budget
            ]

        else:

            results = [
                dish for dish in results
                if float(dish.get("price") or 0) <= budget
            ]

    # =====================================================
    # SPICE PREFERENCE
    # =====================================================

    spice_match = re.search(
        r"spice\s*level\s*(below|under|less than|above|over|"
        r"greater than|at least|at most|maximum|minimum)\s*(\d+)",
        query
    )

    if spice_match:

        operator = spice_match.group(1)
        spice_value = int(spice_match.group(2))

        if operator in ("below", "under", "less than"):

            results = [
                dish for dish in results
                if dish.get("spice_level") is not None
                and int(dish["spice_level"]) < spice_value
            ]

        elif operator in ("above", "over", "greater than"):

            results = [
                dish for dish in results
                if dish.get("spice_level") is not None
                and int(dish["spice_level"]) > spice_value
            ]

        elif operator in ("at most", "maximum"):

            results = [
                dish for dish in results
                if dish.get("spice_level") is not None
                and int(dish["spice_level"]) <= spice_value
            ]

        elif operator in ("at least", "minimum"):

            results = [
                dish for dish in results
                if dish.get("spice_level") is not None
                and int(dish["spice_level"]) >= spice_value
            ]

    elif re.search(r"\b(very spicy|extra spicy)\b", query):

        results = [
            dish for dish in results
            if dish.get("spice_level") is not None
            and int(dish["spice_level"]) >= 4
        ]

    elif re.search(r"\b(mild|mildly|less spicy)\b", query):

        results = [
            dish for dish in results
            if dish.get("spice_level") is not None
            and int(dish["spice_level"]) <= 2
        ]

    elif re.search(r"\bspicy\b", query):

        results = [
            dish for dish in results
            if dish.get("spice_level") is not None
            and int(dish["spice_level"]) >= 3
        ]

    # =====================================================
    # PREPARATION TIME
    # =====================================================

    prep_match = re.search(
        r"\b(?:prep(?:aration)?\s*time|prepared\s*in|"
        r"takes?|requires?)\s*"
        r"(under|below|less than|within|at most)?\s*"
        r"(\d+)\s*minutes?\b"
        r"|"
        r"\b(under|below|less than|within|at most)\s*"
        r"(\d+)\s*minutes?\b",
        query
    )

    if prep_match:

        operator = (
            prep_match.group(1)
            or prep_match.group(3)
            or "within"
        )

        maximum_prep_time = int(
            prep_match.group(2)
            or prep_match.group(4)
        )

        if operator in ("under", "below", "less than"):

            results = [
                dish for dish in results
                if dish.get("prep_minutes") is not None
                and int(dish["prep_minutes"]) < maximum_prep_time
            ]

        else:

            results = [
                dish for dish in results
                if dish.get("prep_minutes") is not None
                and int(dish["prep_minutes"]) <= maximum_prep_time
            ]

    elif re.search(
        r"\b(quick|quickly|fast|less waiting)\b",
        query
    ):

        results = [
            dish for dish in results
            if dish.get("prep_minutes") is not None
            and int(dish["prep_minutes"]) <= 15
        ]

    # =====================================================
    # MINIMUM RATING
    # =====================================================

    rating_match = re.search(
        r"(?:rating|rated)\s*"
        r"(above|over|greater than|at least|minimum|"
        r"below|under|less than|at most|maximum)?\s*"
        r"(\d+(?:\.\d+)?)"
        r"|"
        r"(above|over|greater than|at least|minimum|"
        r"below|under|less than|at most|maximum)"
        r"\s*(\d+(?:\.\d+)?)\s*"
        r"(?:rating|stars?)",
        query
    )

    if rating_match:

        if rating_match.group(2):

            operator = rating_match.group(1) or "at least"
            rating_value = float(rating_match.group(2))

        else:

            operator = rating_match.group(3)
            rating_value = float(rating_match.group(4))

        if operator in ("above", "over", "greater than"):

            results = [
                dish for dish in results
                if float(dish.get("rating") or 0) > rating_value
            ]

        elif operator in ("below", "under", "less than"):

            results = [
                dish for dish in results
                if float(dish.get("rating") or 0) < rating_value
            ]

        elif operator in ("at most", "maximum"):

            results = [
                dish for dish in results
                if float(dish.get("rating") or 0) <= rating_value
            ]

        elif operator in ("at least", "minimum"):

            results = [
                dish for dish in results
                if float(dish.get("rating") or 0) >= rating_value
            ]

    # =====================================================
    # SPECIFIC DISH MATCHING
    # =====================================================

    if selected_dish:

        normalized_selected_dish = normalize_dish_name(
            selected_dish
        )

        exact_matches = []
        related_matches = []

        for dish in results:

            normalized_name = normalize_dish_name(
                dish.get("name", "")
            )

            # Exact match, including size variants

            if (
                normalized_name == normalized_selected_dish
                or normalized_name.startswith(
                    normalized_selected_dish + " "
                )
            ):

                exact_matches.append(dish)

            elif normalized_selected_dish in normalized_name:

                related_matches.append(dish)

        if exact_matches:

            results = exact_matches

        else:

            results = related_matches

    # =====================================================
    # DISH CATEGORY MATCHING
    # =====================================================

    elif selected_category:

        category_keywords = DISH_CATEGORIES[
            selected_category
        ]

        results = [
            dish for dish in results

            if any(
                keyword in normalize_dish_name(
                    dish.get("name", "")
                )
                for keyword in category_keywords
            )
        ]

    # =====================================================
    # SORTING
    # =====================================================

    if any(term in query for term in [
        "cheapest",
        "lowest price",
        "affordable",
        "cheaper"
    ]):

        results.sort(
            key=lambda dish: (
                float(dish.get("price") or 0),
                -float(dish.get("rating") or 0)
            )
        )

    elif any(term in query for term in [
        "most expensive",
        "highest price",
        "expensive first",
        "descending price",
        "price descending",
        "high to low",
        "highest to lowest"
    ]):

        results.sort(
            key=lambda dish: float(dish.get("price") or 0),
            reverse=True
        )

    elif any(term in query for term in [
        "lowest rating",
        "lowest-rated",
        "lowest rated",
        "rating ascending",
        "ascending rating",
        "low to high",
        "lowest to highest"
    ]):

        results.sort(
            key=lambda dish: float(dish.get("rating") or 0)
        )

    else:

        results.sort(
            key=lambda dish: float(
                dish.get("rating") or 0
            ),
            reverse=True
        )

    # =====================================================
    # NO RESULTS
    # =====================================================

    if not results:

        if vegan_requested:

            message = (
                "No verified vegan dishes currently match "
                "your requirements. Our dataset does not "
                "contain enough verified vegan information. "
                "Please confirm ingredients and preparation "
                "directly with the restaurant."
            )

        elif excluded_allergens:

            message = (
                "No dishes match all your preferences with "
                "verified allergen information. Please try "
                "changing your requirements or contact "
                "the restaurant directly."
            )

        elif selected_dish:

            message = (
                f"Sorry! We couldn't find {selected_dish.title()} "
                "matching your requirements. Please try changing "
                "your budget or checking another restaurant."
            )

        elif selected_category:

            message = (
                f"Sorry! We couldn't find any "
                f"{selected_category} dishes matching "
                "your requirements. Please try changing "
                "your filters."
            )

        else:

            message = (
                "Sorry! No dishes match all your preferences. "
                "Please try changing your requirements."
            )

        return {
            "message": message,
            "results": []
        }

    # =====================================================
    # RECOMMENDATION DIVERSITY
    # =====================================================

    results = diversify_results(
        results,
        limit=10
    )

    # =====================================================
    # FINAL RESPONSE
    # =====================================================

    if vegan_requested:

        message = (
            "Here are dishes marked as verified vegan "
            "in our dataset. Please confirm preparation "
            "and cross-contact details with the restaurant."
        )

    elif excluded_allergens:

        message = (
            "Dishes with listed excluded allergens and dishes "
            "with unverified allergen information have been "
            "filtered out. This does NOT guarantee allergy safety. "
            "Please confirm ingredients and cross-contact risks "
            "directly with the restaurant."
        )

    else:

        message = "Here are the matching dishes."

    return {
        "message": message,
        "results": results
    }