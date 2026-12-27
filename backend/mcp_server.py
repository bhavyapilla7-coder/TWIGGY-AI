import os
import json
import hashlib
from datetime import datetime, timezone, timedelta
from uuid import uuid4

from mcp.server.fastmcp import FastMCP
from mcp.server.auth.provider import AccessToken, TokenVerifier
from mcp.server.auth.settings import AuthSettings
from mcp.server.auth.middleware.auth_context import get_access_token

from backend.database import get_connection


# --------------------------------------------------
# AUTHENTICATION
# --------------------------------------------------

def hash_token(token):
    return hashlib.sha256(token.encode()).hexdigest()


class TwiggyTokenVerifier(TokenVerifier):

    async def verify_token(self, token: str) -> AccessToken | None:

        connection = get_connection()

        try:
            user = connection.execute(
                """
                SELECT user_id, diet, allergens, city, budget
                FROM users
                WHERE token_hash = ?
                """,
                (hash_token(token),)
            ).fetchone()

            if not user:
                return None

            return AccessToken(
                token=token,
                client_id="twiggy-eval",
                scopes=["twiggy"],
                subject=user["user_id"],
                claims={
                    "diet": user["diet"],
                    "allergens": user["allergens"],
                    "city": user["city"],
                    "budget": user["budget"]
                }
            )

        finally:
            connection.close()


verifier = TwiggyTokenVerifier()

mcp = FastMCP(
    "Twiggy AI",
    token_verifier=verifier,
    auth=AuthSettings(
        issuer_url="https://twiggy-ai-b73f.onrender.com",
        resource_server_url="https://twiggy-ai-b73f.onrender.com",
        required_scopes=["twiggy"],
        validate_token_resource=False
    ),
    streamable_http_path="/mcp",
    stateless_http=True
)


# --------------------------------------------------
# AUTHENTICATED USER
# --------------------------------------------------

def current_user():

    access_token = get_access_token()

    if not access_token or not access_token.subject:
        raise PermissionError("Authentication required.")

    connection = get_connection()

    try:
        user = connection.execute(
            """
            SELECT user_id, diet, allergens, city, budget
            FROM users
            WHERE user_id = ?
            """,
            (access_token.subject,)
        ).fetchone()

        if not user:
            raise PermissionError("User not found.")

        result = dict(user)
        result["allergens"] = json.loads(result["allergens"])

        return result

    finally:
        connection.close()


# --------------------------------------------------
# DIET AND ALLERGEN GUARDRAILS
# --------------------------------------------------

def validate_dish(dish, user):

    diet = user["diet"]
    allergens = user["allergens"]

    dish_allergens = json.loads(dish["allergens"] or "[]")

    if set(a.lower() for a in dish_allergens) & set(
        a.lower() for a in allergens
    ):
        raise ValueError("Dish contains an allergen in your profile.")

    veg_type = dish["veg_type"].lower()

    if diet == "veg" and veg_type != "veg":
        raise ValueError("This dish does not match your vegetarian preference.")

    if diet == "jain" and (
        veg_type != "veg" or not dish["jain_friendly"]
    ):
        raise ValueError("This dish does not satisfy your Jain preference.")

    if diet == "eggetarian" and veg_type == "nonveg":
        raise ValueError("This dish does not match your eggetarian preference.")


# --------------------------------------------------
# TOOL 1: SEARCH RESTAURANTS
# --------------------------------------------------

@mcp.tool()
def search_restaurants(
    cuisine: str = "",
    min_rating: float = 0,
    max_price: float = 100000,
    city: str = ""
):
    """Search restaurants using cuisine, rating, price and city filters."""

    user = current_user()
    city = city.strip() or user["city"]

    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT r.*
            FROM restaurants r
            WHERE LOWER(r.city) = LOWER(?)
              AND r.is_open = 1
              AND r.rating >= ?
              AND (? = '' OR LOWER(r.cuisine) LIKE LOWER(?))
              AND EXISTS (
                  SELECT 1
                  FROM dishes d
                  WHERE d.restaurant_id = r.id
                    AND d.price <= ?
              )
            ORDER BY r.rating DESC
            """,
            (
                city,
                min_rating,
                cuisine,
                f"%{cuisine}%",
                min(max_price, user["budget"])
            )
        ).fetchall()

        return [dict(row) for row in rows]

    finally:
        connection.close()


# --------------------------------------------------
# TOOL 2: GET MENU
# --------------------------------------------------

@mcp.tool()
def get_menu(restaurant_id: str):
    """Get the menu of a restaurant with dietary and allergen information."""

    user = current_user()

    connection = get_connection()

    try:
        restaurant = connection.execute(
            "SELECT * FROM restaurants WHERE id = ?",
            (restaurant_id,)
        ).fetchone()

        if not restaurant:
            return {"error": "Restaurant not found."}

        rows = connection.execute(
            """
            SELECT *
            FROM dishes
            WHERE restaurant_id = ?
            """,
            (restaurant_id,)
        ).fetchall()

        dishes = []

        for row in rows:
            dish = dict(row)

            try:
                validate_dish(dish, user)
                dish["eligible"] = True
            except ValueError as error:
                dish["eligible"] = False
                dish["restriction"] = str(error)

            dishes.append(dish)

        return {
            "restaurant": dict(restaurant),
            "dishes": dishes
        }

    finally:
        connection.close()


# --------------------------------------------------
# TOOL 3: ADD TO CART
# --------------------------------------------------

@mcp.tool()
def add_to_cart(item_id: str, quantity: int):
    """Add an eligible dish to the authenticated user's cart."""

    if quantity <= 0:
        return {"error": "Quantity must be positive."}

    user = current_user()

    connection = get_connection()

    try:
        dish = connection.execute(
            """
            SELECT d.*, r.is_open
            FROM dishes d
            JOIN restaurants r ON d.restaurant_id = r.id
            WHERE d.id = ?
            """,
            (item_id,)
        ).fetchone()

        if not dish:
            return {"error": "Dish not found."}

        dish = dict(dish)

        if not dish["is_open"]:
            return {"error": "Restaurant is closed."}

        validate_dish(dish, user)

        existing = connection.execute(
            """
            SELECT id, quantity
            FROM cart_items
            WHERE item_id = ? AND user_id = ?
            """,
            (item_id, user["user_id"])
        ).fetchone()

        if existing:
            connection.execute(
                """
                UPDATE cart_items
                SET quantity = quantity + ?
                WHERE id = ?
                """,
                (quantity, existing["id"])
            )
        else:
            connection.execute(
                """
                INSERT INTO cart_items (item_id, quantity, user_id)
                VALUES (?, ?, ?)
                """,
                (item_id, quantity, user["user_id"])
            )

        connection.commit()

        return {
            "message": "Added to cart.",
            "item_id": item_id,
            "quantity_added": quantity
        }

    except ValueError as error:
        return {"error": str(error)}

    finally:
        connection.close()


# --------------------------------------------------
# TOOL 4: VIEW CART
# --------------------------------------------------

@mcp.tool()
def view_cart():
    """View the authenticated user's shopping cart."""

    user = current_user()

    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT
                c.item_id,
                c.quantity,
                d.name,
                d.price,
                r.name AS restaurant
            FROM cart_items c
            JOIN dishes d ON c.item_id = d.id
            JOIN restaurants r ON d.restaurant_id = r.id
            WHERE c.user_id = ?
            """,
            (user["user_id"],)
        ).fetchall()

        items = [dict(row) for row in rows]

        total = sum(
            item["price"] * item["quantity"]
            for item in items
        )

        return {
            "items": items,
            "total": round(total, 2),
            "budget": user["budget"]
        }

    finally:
        connection.close()


# --------------------------------------------------
# TOOL 5: PREVIEW ORDER
# --------------------------------------------------

@mcp.tool()
def preview_order():
    """Preview the cart and generate an expiring confirmation ID."""

    user = current_user()

    connection = get_connection()

    try:
        rows = connection.execute(
            """
            SELECT c.item_id, c.quantity, d.name, d.price,
                   d.allergens, d.veg_type, d.jain_friendly,
                   r.is_open
            FROM cart_items c
            JOIN dishes d ON c.item_id = d.id
            JOIN restaurants r ON d.restaurant_id = r.id
            WHERE c.user_id = ?
            ORDER BY c.item_id
            """,
            (user["user_id"],)
        ).fetchall()

        if not rows:
            return {"error": "Your cart is empty."}

        snapshot = []
        total = 0

        for row in rows:
            item = dict(row)

            if not item["is_open"]:
                return {"error": "A restaurant in your cart is closed."}

            validate_dish(item, user)

            snapshot.append({
                "item_id": item["item_id"],
                "quantity": item["quantity"]
            })

            total += item["price"] * item["quantity"]

        if total > user["budget"]:
            return {
                "error": "Order exceeds your configured budget.",
                "total": round(total, 2),
                "budget": user["budget"]
            }

        confirmation_id = str(uuid4())

        expires_at = (
            datetime.now(timezone.utc) + timedelta(minutes=10)
        ).isoformat()

        connection.execute(
            """
            INSERT INTO order_previews (
                confirmation_id,
                user_id,
                cart_snapshot,
                total,
                expires_at
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                confirmation_id,
                user["user_id"],
                json.dumps(snapshot),
                total,
                expires_at
            )
        )

        connection.commit()

        return {
            "items": snapshot,
            "total": round(total, 2),
            "confirmation_id": confirmation_id,
            "expires_at": expires_at,
            "confirmation_required": True,
            "additional_confirmation_required": total > 2000
        }

    except ValueError as error:
        return {"error": str(error)}

    finally:
        connection.close()


# --------------------------------------------------
# TOOL 6: PLACE ORDER
# --------------------------------------------------

@mcp.tool()
def place_order(
    confirmation_id: str,
    confirmed_over_2000: bool = False
):
    """Place an order using a valid preview confirmation ID."""

    user = current_user()

    connection = get_connection()

    try:
        preview = connection.execute(
            """
            SELECT *
            FROM order_previews
            WHERE confirmation_id = ?
              AND user_id = ?
              AND used_at IS NULL
            """,
            (confirmation_id, user["user_id"])
        ).fetchone()

        if not preview:
            return {"error": "Invalid or already-used confirmation ID."}

        expiry = datetime.fromisoformat(preview["expires_at"])

        if expiry <= datetime.now(timezone.utc):
            return {"error": "Confirmation ID has expired. Preview again."}

        if preview["total"] > 2000 and not confirmed_over_2000:
            return {
                "confirmation_required": True,
                "message": "Order exceeds ₹2,000. Please explicitly confirm."
            }

        rows = connection.execute(
            """
            SELECT c.item_id, c.quantity, d.price, d.allergens,
                   d.veg_type, d.jain_friendly, r.is_open
            FROM cart_items c
            JOIN dishes d ON c.item_id = d.id
            JOIN restaurants r ON d.restaurant_id = r.id
            WHERE c.user_id = ?
            ORDER BY c.item_id
            """,
            (user["user_id"],)
        ).fetchall()

        current_snapshot = [
            {
                "item_id": row["item_id"],
                "quantity": row["quantity"]
            }
            for row in rows
        ]

        saved_snapshot = json.loads(preview["cart_snapshot"])

        if current_snapshot != saved_snapshot:
            return {"error": "Cart changed. Please preview again."}

        if not rows:
            return {"error": "Cart is empty."}

        total = 0

        for row in rows:
            if not row["is_open"]:
                return {"error": "A restaurant is closed."}

            validate_dish(dict(row), user)
            total += row["price"] * row["quantity"]

        if total > user["budget"]:
            return {"error": "Order exceeds your configured budget."}

        connection.execute(
            "INSERT INTO orders (status, user_id) VALUES (?, ?)",
            ("Order placed", user["user_id"])
        )

        order_id = connection.execute(
            "SELECT last_insert_rowid()"
        ).fetchone()[0]

        for row in rows:
            connection.execute(
                """
                INSERT INTO order_items (order_id, dish_id, quantity)
                VALUES (?, ?, ?)
                """,
                (
                    order_id,
                    row["item_id"],
                    row["quantity"]
                )
            )

        connection.execute(
            """
            UPDATE order_previews
            SET used_at = ?
            WHERE confirmation_id = ?
            """,
            (
                datetime.now(timezone.utc).isoformat(),
                confirmation_id
            )
        )

        connection.execute(
            "DELETE FROM cart_items WHERE user_id = ?",
            (user["user_id"],)
        )

        connection.commit()

        return {
            "message": "Order placed successfully!",
            "order_id": order_id,
            "total": round(total, 2),
            "status": "Order placed"
        }

    except ValueError as error:
        connection.rollback()
        return {"error": str(error)}

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


# --------------------------------------------------
# TOOL 7: TRACK ORDER
# --------------------------------------------------

@mcp.tool()
def track_order(order_id: int):
    """Track an order belonging to the authenticated user."""

    user = current_user()

    connection = get_connection()

    try:
        order = connection.execute(
            """
            SELECT order_id, status
            FROM orders
            WHERE order_id = ? AND user_id = ?
            """,
            (order_id, user["user_id"])
        ).fetchone()

        if not order:
            return {"error": "Order not found."}

        return dict(order)

    finally:
        connection.close()


# --------------------------------------------------
# TOOL 8: CANCEL ORDER
# --------------------------------------------------

@mcp.tool()
def cancel_order(order_id: int):
    """Cancel an eligible order belonging to the authenticated user."""

    user = current_user()

    connection = get_connection()

    try:
        order = connection.execute(
            """
            SELECT order_id, status
            FROM orders
            WHERE order_id = ? AND user_id = ?
            """,
            (order_id, user["user_id"])
        ).fetchone()

        if not order:
            return {"error": "Order not found."}

        if order["status"] != "Order placed":
            return {
                "error": "This order can no longer be cancelled.",
                "current_status": order["status"]
            }

        connection.execute(
            """
            UPDATE orders
            SET status = 'Cancelled'
            WHERE order_id = ? AND user_id = ?
            """,
            (order_id, user["user_id"])
        )

        connection.commit()

        return {
            "message": "Order cancelled successfully.",
            "order_id": order_id,
            "status": "Cancelled"
        }

    finally:
        connection.close()


if __name__ == "__main__":
    mcp.run(transport="streamable-http")