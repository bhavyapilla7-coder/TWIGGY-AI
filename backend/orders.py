from backend.database import get_connection


def place_order(cart):

    if not cart:
        return {"message": "Cart is empty!"}

    connection = get_connection()
    cursor = connection.cursor()

    try:
        # Create a new order
        cursor.execute(
            "INSERT INTO orders (status) VALUES (?)",
            ("Order placed",)
        )

        order_id = cursor.lastrowid

        order_items = []

        # Save every cart item
        for item in cart:

            dish_id = item["item_id"]
            quantity = item["quantity"]

            if quantity <= 0:
                raise ValueError("Quantity must be positive")

            cursor.execute(
                "SELECT id, name, price FROM dishes WHERE id = ?",
                (dish_id,)
            )

            dish = cursor.fetchone()

            if dish is None:
                raise ValueError(f"Dish {dish_id} not found")

            cursor.execute("""
                INSERT INTO order_items
                (order_id, dish_id, quantity)
                VALUES (?, ?, ?)
            """, (order_id, dish_id, quantity))

            order_items.append({
                "dish_id": dish_id,
                "dish_name": dish["name"],
                "price": dish["price"],
                "quantity": quantity
            })

        connection.commit()

        return {
            "order_id": order_id,
            "items": order_items,
            "status": "Order placed"
        }

    except (ValueError, KeyError) as error:
        connection.rollback()
        return {"message": str(error)}

    finally:
        connection.close()


def get_orders():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM orders ORDER BY order_id")

    orders = []

    for order in cursor.fetchall():

        cursor.execute("""
            SELECT order_items.dish_id,
                   dishes.name AS dish_name,
                   dishes.price,
                   order_items.quantity
            FROM order_items
            JOIN dishes ON dishes.id = order_items.dish_id
            WHERE order_items.order_id = ?
        """, (order["order_id"],))

        items = [dict(row) for row in cursor.fetchall()]

        orders.append({
            "order_id": order["order_id"],
            "status": order["status"],
            "items": items
        })

    connection.close()

    return orders


def track_order(order_id: int):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT * FROM orders WHERE order_id = ?",
        (order_id,)
    )

    order = cursor.fetchone()
    connection.close()

    if order is None:
        return {"message": "Order not found"}

    return {
        "order_id": order["order_id"],
        "status": order["status"]
    }


def update_order_status(order_id: int, new_status: str):

    allowed_statuses = [
        "Order placed",
        "Preparing",
        "Out for Delivery",
        "Delivered"
    ]

    # Validate status
    if new_status not in allowed_statuses:
        return {
            "message": "Invalid order status!",
            "allowed_statuses": allowed_statuses
        }

    connection = get_connection()
    cursor = connection.cursor()

    # Get current order status
    cursor.execute(
        "SELECT status FROM orders WHERE order_id = ?",
        (order_id,)
    )

    current_order = cursor.fetchone()

    # Check whether order exists
    if current_order is None:
        connection.close()
        return {"message": "Order not found"}

    current_status = current_order["status"]

    # Check status progression
    current_index = allowed_statuses.index(current_status)
    new_index = allowed_statuses.index(new_status)

    if new_index != current_index + 1:
        connection.close()
        return {
            "message": "Invalid status progression!",
            "current_status": current_status,
            "requested_status": new_status
        }

    # Update order status
    cursor.execute(
        "UPDATE orders SET status = ? WHERE order_id = ?",
        (new_status, order_id)
    )

    connection.commit()

    # Fetch updated order
    cursor.execute(
        "SELECT * FROM orders WHERE order_id = ?",
        (order_id,)
    )

    order = dict(cursor.fetchone())

    connection.close()

    return {
        "message": "Order status updated!",
        "order": order
    }

def preview_order(cart):

    if not cart:
        return {
            "message": "Your cart is empty!",
            "items": [],
            "total": 0
        }

    total = sum(
        item["price"] * item["quantity"]
        for item in cart
    )

    return {
        "message": "Please review your order before confirming.",
        "items": cart,
        "total": total,
        "confirmation_required": True
    }
def confirm_order(confirmed: bool):

    if not confirmed:
        return {
            "message": "Order cancelled. Nothing was placed."
        }

    from backend.cart import view_cart, clear_cart

    cart = view_cart()

    if not cart:
        return {"message": "Your cart is empty!"}

    result = place_order(cart)

    if "order_id" in result:
        clear_cart()

    return result