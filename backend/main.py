from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.restaurants import restaurants
from backend.menu import menus
from backend.cart import add_to_cart, view_cart,get_cart_summary,remove_from_cart,update_cart_quantity
from backend.orders import place_order, get_orders,confirm_order,preview_order
from backend.cart import clear_cart
from backend.orders import track_order,update_order_status
from backend.agent import recommend_food
from backend.dish_agent import recommend_dishes
from backend.database import initialize_database,get_connection 
from backend.chat_agent import chat_with_twiggy

app = FastAPI(title="Twiggy AI")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
@app.on_event("startup")
def startup():
    initialize_database()


@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy AI!",
        "status": "Backend is running"
    }


@app.get("/restaurants")
def get_restaurants():

    connection = get_connection()

    cursor = connection.cursor()

    cursor.execute("SELECT * FROM restaurants")

    results = cursor.fetchall()

    connection.close()

    return [dict(row) for row in results]


@app.get("/restaurants/search")
def search_restaurants(
    cuisine: str = None,
    vegetarian: bool = None,
    max_price: int = None
):
    results = restaurants

    if cuisine:
        results = [
            r for r in results
            if r["cuisine"].lower() == cuisine.lower()
        ]

    if vegetarian is not None:
        results = [
            r for r in results
            if r["is_vegetarian"] == vegetarian
        ]

    if max_price is not None:
        results = [
            r for r in results
            if r["price"] <= max_price
        ]

    return results
@app.get("/restaurants/{restaurant_id}/menu")
def get_menu(restaurant_id: int):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT * FROM dishes WHERE restaurant_id = ?",
        (restaurant_id,)
    )

    results = cursor.fetchall()

    connection.close()

    return [dict(row) for row in results]
@app.post("/cart/add")
def add_item(item_id: int, quantity: int):

    return add_to_cart(item_id, quantity)

@app.delete("/cart/remove/{item_id}")
def remove_cart_item(item_id: int):
    return remove_from_cart(item_id)

@app.put("/cart/update/{item_id}")
def update_cart_item(item_id: int, quantity: int):
    return update_cart_quantity(item_id, quantity)

@app.get("/cart")
def get_cart():

    return view_cart()

@app.get("/cart/summary")
def cart_summary():

    return get_cart_summary()

@app.post("/cart/clear")
def empty_cart():

    return clear_cart()


@app.get("/orders")
def list_orders():
    return get_orders()


@app.post("/orders/place")
def create_order():

    return {
        "message": "Please review your cart and use /orders/confirm to place your order.",
        "confirmation_required": True
    }
@app.get("/orders/preview")
def preview_customer_order():

    current_cart = view_cart()

    return preview_order(current_cart)

@app.post("/orders/confirm")
def confirm_customer_order(confirmed: bool):

    return confirm_order(confirmed)

@app.get("/orders/{order_id}/track")
def track_order_status(order_id: int):
    return track_order(order_id)
@app.put("/orders/{order_id}/status")
def change_order_status(order_id: int, new_status: str):
    return update_order_status(order_id, new_status)
@app.get("/agent/recommend")
def food_recommendation(query: str):
    return recommend_food(query)
@app.get("/agent/recommend-dishes")
def dish_recommendation(query: str):
    return recommend_dishes(query)

@app.get("/chat")
def chat(query: str):
    return chat_with_twiggy(query)
