from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from backend.auth import create_user
from fastapi.middleware.cors import CORSMiddleware
import os

from backend.cart import (
    add_to_cart,
    view_cart,
    get_cart_summary,
    remove_from_cart,
    update_cart_quantity,
    clear_cart
)

from backend.orders import (
    get_orders,
    confirm_order,
    preview_order,
    track_order,
    update_order_status
)

from backend.agent import recommend_food
from backend.dish_agent import recommend_dishes
from backend.database import initialize_database, get_connection
from backend.chat_agent import chat_with_twiggy
from backend.mcp_server import mcp


app = FastAPI(
    title="Twiggy AI",
    description="AI-powered food discovery, recommendations and ordering platform.",
    version="1.0.0"
)


frontend_origins = os.getenv(
    "FRONTEND_URL",
    "http://localhost:5173"
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[origin.strip() for origin in frontend_origins],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    initialize_database()


@app.get("/", tags=["General"])
def home():
    return {
        "message": "Welcome to Twiggy AI!",
        "status": "Backend is running"
    }


@app.get("/health", tags=["General"])
def health():
    return {"status": "healthy"}

class EvalProfile(BaseModel):
    diet: str
    allergens: list[str] = []
    city: str
    budget: float = Field(gt=0)


@app.post("/api/eval/token", tags=["Authentication"])
def create_eval_token(profile: EvalProfile):

    try:
        token = create_user(profile.model_dump())

        return {
            "token": token
        }

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@app.get("/restaurants", tags=["Restaurants"])
def get_restaurants():

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            r.id,
            r.name,
            r.city,
            r.cuisine,
            r.lat,
            r.lng,
            r.rating,
            r.open_hours,
            r.is_open,
            r.price_band,
            (
                SELECT MIN(d.price)
                FROM dishes d
                WHERE d.restaurant_id = r.id
            ) AS price
        FROM restaurants r
    """)

    results = cursor.fetchall()
    connection.close()

    return [dict(row) for row in results]


@app.get("/restaurants/search", tags=["Restaurants"])
def search_restaurants(
    cuisine: str = None,
    vegetarian: bool = None,
    max_price: int = None
):

    connection = get_connection()
    cursor = connection.cursor()

    query = """
        SELECT DISTINCT
            r.id,
            r.name,
            r.city,
            r.cuisine,
            r.lat,
            r.lng,
            r.rating,
            r.open_hours,
            r.is_open,
            r.price_band
        FROM restaurants r
        JOIN dishes d ON r.id = d.restaurant_id
        WHERE r.is_open = 1
    """

    params = []

    if cuisine:
        query += " AND LOWER(r.cuisine) = LOWER(?)"
        params.append(cuisine)

    if vegetarian is not None:
        if vegetarian:
            query += " AND d.veg_type = 'veg'"
        else:
            query += " AND d.veg_type = 'nonveg'"

    if max_price is not None:
        query += " AND d.price <= ?"
        params.append(max_price)

    cursor.execute(query, params)

    results = [dict(row) for row in cursor.fetchall()]

    connection.close()

    return results


@app.get("/restaurants/{restaurant_id}/menu", tags=["Restaurants"])
def get_menu(restaurant_id: str):

    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT * FROM dishes WHERE restaurant_id = ?",
        (restaurant_id,)
    )

    results = cursor.fetchall()
    connection.close()

    return [dict(row) for row in results]


@app.post("/cart/add", tags=["Cart"])
def add_item(item_id: str, quantity: int):
    return add_to_cart(item_id, quantity)


@app.delete("/cart/remove/{item_id}", tags=["Cart"])
def remove_cart_item(item_id: str):
    return remove_from_cart(item_id)


@app.put("/cart/update/{item_id}", tags=["Cart"])
def update_cart_item(item_id: str, quantity: int):
    return update_cart_quantity(item_id, quantity)


@app.get("/cart", tags=["Cart"])
def get_cart():
    return view_cart()


@app.get("/cart/summary", tags=["Cart"])
def cart_summary():
    return get_cart_summary()


@app.post("/cart/clear", tags=["Cart"])
def empty_cart():
    return clear_cart()


@app.get("/orders", tags=["Orders"])
def list_orders():
    return get_orders()


@app.get("/orders/preview", tags=["Orders"])
def preview_customer_order():

    current_cart = view_cart()

    return preview_order(current_cart)


@app.post("/orders/confirm", tags=["Orders"])
def confirm_customer_order(confirmed: bool):
    return confirm_order(confirmed)


@app.get("/orders/{order_id}/track", tags=["Orders"])
def track_order_status(order_id: int):
    return track_order(order_id)


@app.put("/orders/{order_id}/status", tags=["Orders"])
def change_order_status(order_id: int, new_status: str):
    return update_order_status(order_id, new_status)


@app.get("/agent/recommend", tags=["AI Recommendations"])
def food_recommendation(query: str):
    return recommend_food(query)


@app.get("/agent/recommend-dishes", tags=["AI Recommendations"])
def dish_recommendation(query: str):
    return recommend_dishes(query)


@app.get("/chat", tags=["AI Chat"])
def chat(query: str):
    return chat_with_twiggy(query)

# Mount authenticated MCP server
app.mount("/", mcp.streamable_http_app())
from contextlib import asynccontextmanager

original_lifespan = app.router.lifespan_context

@asynccontextmanager
async def combined_lifespan(app):
    async with original_lifespan(app):
        async with mcp.session_manager.run():
            yield

app.router.lifespan_context = combined_lifespan