from mcp.server.fastmcp import FastMCP
from backend.database import get_connection
from backend.dish_agent import recommend_dishes as backend_recommend_dishes

from backend.cart import (
    add_to_cart as backend_add_to_cart,
    view_cart as backend_view_cart,
    clear_cart as backend_clear_cart,
    get_cart_summary as backend_get_cart_summary
)

from backend.orders import (
    place_order as backend_place_order,
    get_orders as backend_get_orders,
    track_order as backend_track_order,
    preview_order as backend_preview_order,
    confirm_order as backend_confirm_order
)

mcp = FastMCP("Twiggy AI")


# TOOL 1: Check MCP server
@mcp.tool()
def greet():
    """Check whether Twiggy MCP server is working."""
    return "Welcome to Twiggy AI! MCP server is running."


# TOOL 2: List restaurants
@mcp.tool()
def list_restaurants():
    """Get all available restaurants."""

    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("""
    SELECT
        id,
        name,
        city,
        cuisine,
        lat,
        lng,
        rating,
        open_hours,
        is_open,
        price_band
    FROM restaurants
""")
        return [dict(row) for row in cursor.fetchall()]
    finally:
        connection.close()


@mcp.tool()
def get_menu(restaurant_id: str):
    """Get dishes from a particular restaurant."""

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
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
            FROM dishes
            WHERE restaurant_id = ?
        """, (restaurant_id,))

        return [dict(row) for row in cursor.fetchall()]

    finally:
        connection.close()

@mcp.tool()
def recommend_dishes(query: str):
    """Recommend dishes based on dietary preferences, ingredients, and budget."""
    return backend_recommend_dishes(query)


# TOOL 4: Add to cart
@mcp.tool()
def add_to_cart(item_id: str, quantity: int):
    """Add a dish to the shopping cart."""
    return backend_add_to_cart(item_id, quantity)


# TOOL 5: View cart
@mcp.tool()
def view_cart():
    """View all items in the shopping cart."""
    return backend_view_cart()


# TOOL 6: Clear cart
@mcp.tool()
def clear_cart():
    """Clear all items from the shopping cart."""
    return backend_clear_cart()

# TOOL 7: Get cart summary
@mcp.tool()
def get_cart_summary():
    """Get cart items, quantities and the total price."""
    return backend_get_cart_summary()

# TOOL: Preview order
@mcp.tool()
def preview_order():
    """Preview cart items and total before confirming an order."""

    cart = backend_view_cart()

    return backend_preview_order(cart)


# TOOL 7: Place order
@mcp.tool()
def place_order():
    """Require customer confirmation before placing an order."""

    return {
        "message": "Please preview your order and obtain customer confirmation first.",
        "confirmation_required": True
    }

# TOOL: Confirm order
@mcp.tool()
def confirm_order(confirmed: bool):
    """Place an order only after explicit customer confirmation."""

    return backend_confirm_order(confirmed)


# TOOL 8: Get all orders
@mcp.tool()
def get_orders():
    """Retrieve all previously placed orders."""
    return backend_get_orders()


# TOOL 9: Track order
@mcp.tool()
def track_order(order_id: int):
    """Track the current status of a particular order."""
    return backend_track_order(order_id)


if __name__ == "__main__":
    mcp.run()