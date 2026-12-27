import sqlite3

from backend.database import get_connection


# Single-user demo: stores the current preview and confirmation state.
_pending_order_preview = None
_pending_large_order_confirmation = False


def _get_cart_snapshot(cart):
    """Create a consistent snapshot of cart item IDs and quantities."""
    return sorted(
        (item["item_id"], item["quantity"])
        for item in cart
    )


def place_order(cart):

    if not cart:
        return {"message": "Cart is empty!"}

    connection = get_connection()
    cursor = connection.cursor()

    try:
        order_items = []
        total = 0

        # Validate every item before creating the order.
        for item in cart:

            dish_id = item["item_id"]
            quantity = item["quantity"]

            if not isinstance(quantity, int) or quantity <= 0:
                raise ValueError("Quantity must be a positive integer.")

            cursor.execute("""
                SELECT
                    d.id,
                    d.name,
                    d.price,
                    d.restaurant_id,
                    r.name AS restaurant_name,
                    r.is_open
                FROM dishes d
                JOIN restaurants r
                    ON d.restaurant_id = r.id
                WHERE d.id = ?
            """, (dish_id,))

            dish = cursor.fetchone()

            if dish is None:
                raise ValueError(f"Dish {dish_id} not found.")

            if not dish["is_open"]:
                raise ValueError(
                    f"{dish['restaurant_name']} is currently closed. "
                    "This order cannot be placed."
                )

            item_total = dish["price"] * quantity
            total += item_total

            order_items.append({
                "dish_id": dish_id,
                "dish_name": dish["name"],
                "restaurant_name": dish["restaurant_name"],
                "price": dish["price"],
                "quantity": quantity,
                "item_total": item_total
            })

        # Create the order only after all items are validated.
        cursor.execute(
            "INSERT INTO orders (status) VALUES (?)",
            ("Order placed",)
        )

        order_id = cursor.lastrowid

        for item in order_items:
            cursor.execute("""
                INSERT INTO order_items
                (order_id, dish_id, quantity)
                VALUES (?, ?, ?)
            """, (
                order_id,
                item["dish_id"],
                item["quantity"]
            ))

        connection.commit()

        return {
            "order_id": order_id,
            "items": order_items,
            "total": total,
            "status": "Order placed"
        }

    except (ValueError, KeyError, TypeError) as error:
        connection.rollback()
        return {"message": str(error)}

    except sqlite3.Error:
        connection.rollback()
        return {
            "message": "A database error occurred. Please try again."
        }

    finally:
        connection.close()


def get_orders():

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT * FROM orders ORDER BY order_id"
        )

        orders = []

        for order in cursor.fetchall():

            cursor.execute("""
                SELECT
                    oi.dish_id,
                    d.name AS dish_name,
                    d.price,
                    oi.quantity,
                    r.name AS restaurant_name
                FROM order_items oi
                JOIN dishes d
                    ON d.id = oi.dish_id
                JOIN restaurants r
                    ON r.id = d.restaurant_id
                WHERE oi.order_id = ?
            """, (order["order_id"],))

            items = [dict(row) for row in cursor.fetchall()]

            total = sum(
                item["price"] * item["quantity"]
                for item in items
            )

            orders.append({
                "order_id": order["order_id"],
                "status": order["status"],
                "items": items,
                "total": total
            })

        return orders

    finally:
        connection.close()


def track_order(order_id: int):

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT * FROM orders WHERE order_id = ?",
            (order_id,)
        )

        order = cursor.fetchone()

        if order is None:
            return {"message": "Order not found"}

        return {
            "order_id": order["order_id"],
            "status": order["status"]
        }

    finally:
        connection.close()
def cancel_order(order_id: int):

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT status FROM orders WHERE order_id = ?",
            (order_id,)
        )

        order = cursor.fetchone()

        if order is None:
            return {
                "message": "Order not found."
            }

        current_status = order["status"]

        # Only newly placed orders can be cancelled.
        if current_status != "Order placed":
            return {
                "message": (
                    "This order cannot be cancelled because "
                    f"its current status is '{current_status}'."
                ),
                "order_id": order_id,
                "status": current_status
            }

        # Update only if the order is still awaiting preparation.
        cursor.execute("""
            UPDATE orders
            SET status = ?
            WHERE order_id = ?
            AND status = ?
        """, (
            "Cancelled",
            order_id,
            "Order placed"
        ))

        if cursor.rowcount == 0:
            connection.rollback()

            return {
                "message": "Unable to cancel this order. Please check its status."
            }

        connection.commit()

        return {
            "message": "Your order has been cancelled successfully!",
            "order_id": order_id,
            "status": "Cancelled"
        }

    except sqlite3.Error:

        connection.rollback()

        return {
            "message": "A database error occurred while cancelling the order."
        }

    finally:
        connection.close()

def update_order_status(order_id: int, new_status: str):

    allowed_statuses = [
        "Order placed",
        "Preparing",
        "Out for Delivery",
        "Delivered"
    ]

    if new_status not in allowed_statuses:
        return {
            "message": "Invalid order status!",
            "allowed_statuses": allowed_statuses
        }

    connection = get_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            "SELECT status FROM orders WHERE order_id = ?",
            (order_id,)
        )

        current_order = cursor.fetchone()

        if current_order is None:
            return {"message": "Order not found"}

        current_status = current_order["status"]

        if current_status not in allowed_statuses:
            return {"message": "Current order status is invalid."}

        current_index = allowed_statuses.index(current_status)
        new_index = allowed_statuses.index(new_status)

        if new_index != current_index + 1:
            return {
                "message": "Invalid status progression!",
                "current_status": current_status,
                "requested_status": new_status
            }

        cursor.execute(
            "UPDATE orders SET status = ? WHERE order_id = ?",
            (new_status, order_id)
        )

        connection.commit()

        return {
            "message": "Order status updated!",
            "order": {
                "order_id": order_id,
                "status": new_status
            }
        }

    finally:
        connection.close()


def preview_order(cart):

    global _pending_order_preview
    global _pending_large_order_confirmation

    # A new preview replaces any previous preview.
    _pending_order_preview = None
    _pending_large_order_confirmation = False

    if not cart:
        return {
            "message": "Your cart is empty!",
            "items": [],
            "total": 0,
            "confirmation_required": False
        }

    connection = get_connection()
    cursor = connection.cursor()

    preview_items = []
    total = 0

    try:
        for item in cart:

            dish_id = item["item_id"]
            quantity = item["quantity"]

            if not isinstance(quantity, int) or quantity <= 0:
                raise ValueError("Quantity must be a positive integer.")

            cursor.execute("""
                SELECT
                    d.id,
                    d.name,
                    d.price,
                    r.name AS restaurant_name,
                    r.is_open
                FROM dishes d
                JOIN restaurants r
                    ON d.restaurant_id = r.id
                WHERE d.id = ?
            """, (dish_id,))

            dish = cursor.fetchone()

            if dish is None:
                raise ValueError(f"Dish {dish_id} not found.")

            if not dish["is_open"]:
                raise ValueError(
                    f"{dish['restaurant_name']} is currently closed."
                )

            item_total = dish["price"] * quantity
            total += item_total

            preview_items.append({
                "item_id": dish["id"],
                "name": dish["name"],
                "restaurant_name": dish["restaurant_name"],
                "price": dish["price"],
                "quantity": quantity,
                "item_total": item_total
            })

        large_order = total > 2000

        _pending_large_order_confirmation = large_order

        _pending_order_preview = _get_cart_snapshot(cart)

        return {
            "message": (
                "Your order exceeds ₹2,000. "
                "Please review the total and confirm again."
                if large_order
                else "Please review your order before confirming."
            ),
            "items": preview_items,
            "total": total,
            "large_order": large_order,
            "confirmation_required": True
        }

    except (ValueError, KeyError, TypeError) as error:

        _pending_order_preview = None
        _pending_large_order_confirmation = False

        return {
            "message": str(error),
            "items": [],
            "total": 0,
            "confirmation_required": False
        }

    finally:
        connection.close()


def confirm_order(confirmed: bool):

    global _pending_order_preview
    global _pending_large_order_confirmation

    from backend.cart import view_cart, clear_cart

    # Explicit cancellation.
    if not confirmed:

        _pending_order_preview = None
        _pending_large_order_confirmation = False

        return {
            "message": "Order cancelled. Nothing was placed.",
            "confirmation_required": False
        }

    # A preview must exist before confirmation.
    if _pending_order_preview is None:
        return {
            "message": "Please preview your current cart before confirming.",
            "confirmation_required": True
        }

    cart = view_cart()

    if not cart:

        _pending_order_preview = None
        _pending_large_order_confirmation = False

        return {
            "message": "Your cart is empty!",
            "confirmation_required": False
        }

    try:
        current_cart = _get_cart_snapshot(cart)

    except (KeyError, TypeError):
        _pending_order_preview = None
        _pending_large_order_confirmation = False

        return {
            "message": "Unable to validate your cart. Please preview again.",
            "confirmation_required": True
        }

    # Reject confirmation if the cart has changed since preview.
    if current_cart != _pending_order_preview:

        _pending_order_preview = None
        _pending_large_order_confirmation = False

        return {
            "message": "Your cart has changed. Please preview your current cart again.",
            "confirmation_required": True
        }

    # Large orders require an additional explicit confirmation.
    if _pending_large_order_confirmation:

        _pending_large_order_confirmation = False

        return {
            "message": (
                "This order exceeds ₹2,000. "
                "Please confirm once more to proceed."
            ),
            "second_confirmation_required": True,
            "confirmation_required": True
        }

    # Final confirmation: create the order.
    result = place_order(cart)

    _pending_order_preview = None
    _pending_large_order_confirmation = False

    if "order_id" in result:
        clear_cart()

    return result