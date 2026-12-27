from backend.database import get_connection


# =========================================================
# 1. ADD ITEM TO CART
# =========================================================

def add_to_cart(item_id: str, quantity: int):

    if quantity <= 0:
        return {"message": "Quantity must be greater than zero"}

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT dishes.id, restaurants.is_open
        FROM dishes
        JOIN restaurants
            ON dishes.restaurant_id = restaurants.id
        WHERE dishes.id = ?
    """, (item_id,))

    dish = cursor.fetchone()

    if dish is None:
        connection.close()
        return {"message": "Dish not found"}

    if not dish["is_open"]:
        connection.close()
        return {
            "message": "Sorry! This restaurant is currently closed. You cannot add its dishes to your cart."
        }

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


# =========================================================
# 2. VIEW CART
# =========================================================

def view_cart():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            cart_items.item_id,
            dishes.name,
            dishes.price,
            cart_items.quantity,
            restaurants.name AS restaurant_name
        FROM cart_items
        JOIN dishes
            ON dishes.id = cart_items.item_id
        JOIN restaurants
            ON restaurants.id = dishes.restaurant_id
    """)

    results = [dict(row) for row in cursor.fetchall()]

    connection.close()

    return results


# =========================================================
# 3. CLEAR ENTIRE CART
# =========================================================

def clear_cart():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT COUNT(*) FROM cart_items")
    item_count = cursor.fetchone()[0]

    if item_count == 0:
        connection.close()

        return {
            "message": "Your cart is already empty!",
            "items": []
        }

    cursor.execute("DELETE FROM cart_items")

    connection.commit()
    connection.close()

    return {
        "message": "Your cart has been cleared successfully!",
        "items": []
    }


# =========================================================
# 4. GET CART SUMMARY
# =========================================================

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


# =========================================================
# 5. REMOVE ITEM FROM CART
# =========================================================

def remove_from_cart(item_id: str):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "DELETE FROM cart_items WHERE item_id = ?",
        (item_id,)
    )

    removed = cursor.rowcount

    connection.commit()
    connection.close()

    if removed == 0:
        return {
            "message": "Item not found in cart"
        }

    return {
        "message": "Item removed from cart!"
    }


# =========================================================
# 6. UPDATE CART QUANTITY
# =========================================================

def update_cart_quantity(item_id: str, quantity: int):

    if quantity <= 0:
        return {
            "message": "Quantity must be greater than zero"
        }

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT restaurants.is_open
        FROM dishes
        JOIN restaurants
            ON restaurants.id = dishes.restaurant_id
        WHERE dishes.id = ?
    """, (item_id,))

    dish = cursor.fetchone()

    if dish is None:
        connection.close()

        return {
            "message": "Dish not found"
        }

    if not dish["is_open"]:
        connection.close()

        return {
            "message": "Cannot update quantity. The restaurant is currently closed."
        }

    cursor.execute(
        "UPDATE cart_items SET quantity = ? WHERE item_id = ?",
        (quantity, item_id)
    )

    updated = cursor.rowcount

    connection.commit()
    connection.close()

    if updated == 0:
        return {
            "message": "Item not found in cart"
        }

    return {
        "message": "Cart quantity updated!",
        "item_id": item_id,
        "quantity": quantity
    }