import hashlib
import secrets
import json
from datetime import datetime, timezone

from fastapi import Header, HTTPException

from backend.database import get_connection


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_user(profile: dict):

    diet = profile.get("diet")
    allergens = profile.get("allergens", [])
    city = profile.get("city")
    budget = profile.get("budget")

    if diet not in ["veg", "jain", "eggetarian", "nonveg"]:
        raise ValueError("Invalid diet.")

    if not isinstance(allergens, list):
        raise ValueError("Allergens must be a list.")

    if not isinstance(city, str) or not city.strip():
        raise ValueError("A valid city is required.")

    if (
        isinstance(budget, bool)
        or not isinstance(budget, (int, float))
        or budget <= 0
    ):
        raise ValueError("Budget must be a positive number.")

    token = secrets.token_urlsafe(32)
    user_id = secrets.token_hex(16)

    connection = get_connection()

    try:
        connection.execute(
            """
            INSERT INTO users (
                user_id,
                token_hash,
                diet,
                allergens,
                city,
                budget,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                hash_token(token),
                diet,
                json.dumps(allergens),
                city.strip(),
                float(budget),
                datetime.now(timezone.utc).isoformat()
            )
        )

        connection.commit()

    finally:
        connection.close()

    return token


def get_authenticated_user(authorization: str | None):

    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid bearer token."
        )

    token = authorization[7:].strip()

    if not token:
        raise HTTPException(
            status_code=401,
            detail="Missing bearer token."
        )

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
            raise HTTPException(
                status_code=401,
                detail="Invalid bearer token."
            )

        return dict(user)

    finally:
        connection.close()


def require_user(authorization: str | None = Header(default=None)):
    return get_authenticated_user(authorization)