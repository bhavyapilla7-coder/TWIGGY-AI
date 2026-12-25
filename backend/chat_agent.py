import re
import ollama
from backend.agent import recommend_food
from backend.dish_agent import recommend_dishes
from backend.cart import add_to_cart, view_cart, get_cart_summary
from backend.orders import preview_order, confirm_order
from backend.database import get_connection

order_preview_pending = False
def chat_with_twiggy(query: str):
    global order_preview_pending

    query = query.lower().strip()
    # Cart total
    if "total" in query or "cart summary" in query:
        return get_cart_summary()

    # Preview order
    if "preview" in query or "review order" in query:
        cart = view_cart()
        result = preview_order(cart)

        if result.get("confirmation_required"):
            order_preview_pending = True

        return result

    # Cancel order confirmation
    if "cancel order" in query:
        if order_preview_pending:
            order_preview_pending = False
            return {"message": "Order cancelled. Nothing was placed."}

        return {"message": "There is no pending order to cancel."}
    
    # Confirm order
    if "confirm order" in query:
        if not order_preview_pending:
            return {"message": "Please preview your order first."}

        order_preview_pending = False
        return confirm_order(True)

        # Track order
    if "track order" in query:

        match = re.search(r"\d+", query)

        if not match:
            return {"message": "Please provide your order ID."}

        order_id = int(match.group())

        from backend.orders import track_order

        return track_order(order_id)
    
    # View cart
    if "show my cart" in query or "view cart" in query:
        cart = view_cart()
        return {
            "message": "Here is your cart!",
            "items": cart
        }

    # Add food to cart
    if "add" in query and "cart" in query:

        match = re.search(r"(\d+)", query)

        if not match:
            return {"message": "Please tell me the quantity."}

        quantity = int(match.group(1))

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("SELECT id, name FROM dishes")
        dishes = cursor.fetchall()
        connection.close()

        dish = next(
            (
                d for d in dishes
                if d["name"].lower() in query
                or (d["name"].lower() + "s") in query
            ),
            None
        )
        if dish is None:
            return {"message": "Sorry, I couldn't find that dish."}

        return add_to_cart(dish["id"], quantity)

    # 1. Greetings
    if query in ["hi", "hello", "hey", "hii", "good morning", "good evening"]:
        return {
            "message": "Hey! Welcome to Twiggy AI! What would you like to eat today?"
        }

    # 2. Help requests
    elif "help" in query:
        return {
            "message": "I can help you find restaurants, discover dishes, filter food by budget, cuisine and dietary preferences!"
        }

    # 3. Restaurant recommendations
    elif any(word in query for word in [
        "restaurant", "restaurants", "place", "places"
    ]):
        results = recommend_food(query)

        if isinstance(results, dict):
            return results

        return {
            "message": "Here are the restaurants I found!",
            "results": results
        }

    # 4. Dish recommendations
    elif re.search(
       r"\b(food|dish|dishes|pizza|biryani|paneer|meal|eat|menu|apple|banana|grapes|allergy|allergic|peanut|milk|gluten|dairy|nut|dinner|breakfast|lunch|snack|hungry)\b",
    query
):
        results = recommend_dishes(query)

        if isinstance(results, dict):
            return results

        return {
            "message": "Here are some dishes for you!",
            "results": results
        }

   # 5. AI-powered responses
    try:
        response = ollama.chat(
            model="llama3.2:3b",
            messages=[
            {
                "role": "system",
                "content": "You are Twiggy AI, a reliable food ordering assistant. Help users with food-related questions. Never invent restaurant names, menus, prices, ingredients, allergens or factual information. If you are unsure, clearly say you don't know. Never claim a dish is allergy-safe without verified information."
            },
            {
                "role": "user",
                "content": query
            }
        ]
    )

        return {
            "message": response["message"]["content"]
    }

    except Exception as e:
        return {
        "message": "Sorry! My AI assistant is temporarily unavailable."
    }