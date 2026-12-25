from backend.database import get_connection


def add_to_cart(item_id: int, quantity: int):

    if quantity <= 0:
        return {"message": "Quantity must be greater than zero"}

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT id FROM dishes WHERE id = ?",
        (item_id,)
    )

    dish = cursor.fetchone()

    if dish is None:
        connection.close()
        return {"message": "Dish not found"}

    cursor.execute(
        "SELECT quantity FROM cart_items WHERE item_id = ?",
        (item_id,)
    )

    existing_items = cursor.fetchall()

    total_quantity = sum(
        item["quantity"] for item in existing_items
    ) + quantity

    cursor.execute(
        "DELETE FROM cart_items WHERE item_id = ?",
        (item_id,)
    )

    cursor.execute("""
        INSERT INTO cart_items (item_id, quantity)
        VALUES (?, ?)
    """, (item_id, total_quantity))

    connection.commit()
    connection.close()

    return {
        "message": "Item added to cart!",
        "item_id": item_id,
        "quantity": total_quantity
    }
def view_cart():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT cart_items.item_id,
               dishes.name,
               dishes.price,
               cart_items.quantity
        FROM cart_items
        JOIN dishes ON dishes.id = cart_items.item_id
    """)

    results = [dict(row) for row in cursor.fetchall()]

    connection.close()

    return results


def clear_cart():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("DELETE FROM cart_items")

    connection.commit()
    connection.close()

    return {"message": "Cart cleared!"}

def get_cart_summary():

    cart = view_cart()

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
        "items": cart,
        "total": total,
        "message": f"Your cart total is ₹{total}"
    }

def remove_from_cart(item_id: int):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "DELETE FROM cart_items WHERE item_id = ?",
        (item_id,)
    )

    connection.commit()

    removed = cursor.rowcount

    connection.close()

    if removed == 0:
        return {"message": "Item not found in cart"}

    return {"message": "Item removed from cart!"}

def update_cart_quantity(item_id: int, quantity: int):

    if quantity <= 0:
        return {"message": "Quantity must be greater than zero"}

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "UPDATE cart_items SET quantity = ? WHERE item_id = ?",
        (quantity, item_id)
    )

    updated = cursor.rowcount

    connection.commit()
    connection.close()

    if updated == 0:
        return {"message": "Item not found in cart"}

    return {
        "message": "Cart quantity updated!",
        "item_id": item_id,
        "quantity": quantity
    }