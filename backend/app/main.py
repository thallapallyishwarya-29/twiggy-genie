import os

import secrets
from contextlib import asynccontextmanager
from app.chat_routes import router as chat_router
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.mcp_server import mcp
from app.data_loader import (
    get_all_restaurants,
    get_all_dishes,
    get_restaurant_by_id,
    get_dishes_by_restaurant
)
from app.database import Base, engine, get_db
from app.user import User
from app.models import UserProfile
from app.auth import get_current_user
from app.cart_routes import router as cart_router
from app.order_routes import router as order_router


# ---------------- MCP SERVER SETUP ----------------

mcp_app = mcp.streamable_http_app()


@asynccontextmanager
async def lifespan(app: FastAPI):

    # Automatically create missing database tables.
    Base.metadata.create_all(bind=engine)

    async with mcp.session_manager.run():
        yield


# ---------------- FASTAPI APPLICATION ----------------

app = FastAPI(
    title="Twiggy Genie API",
    description="AI-powered food ordering platform",
    version="1.0.0",
    lifespan=lifespan
)


# ---------------- CORS CONFIGURATION ----------------

allowed_origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173"
]

frontend_url = os.getenv("FRONTEND_URL", "").strip().rstrip("/")

if frontend_url:
    allowed_origins.append(frontend_url)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# ---------------- BASIC ROUTES ----------------

@app.get("/")
def home():
    return {
        "message": "Welcome to Twiggy Genie!",
        "status": "Backend is running"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


# ---------------- RESTAURANT ROUTES ----------------


@app.get("/restaurants")
def list_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    min_rating: float | None = None,
    max_price_band: int | None = None,
    open_only: bool = False,
    diet: str | None = None
):
    restaurants = get_all_restaurants()

    if city:
        restaurants = [
            r for r in restaurants
            if r["city"].strip().lower() == city.strip().lower()
        ]

    if cuisine:
        restaurants = [
            r for r in restaurants
            if cuisine.strip().lower() in r["cuisine"].lower()
        ]

    if min_rating is not None:
        restaurants = [
            r for r in restaurants
            if r["rating"] >= min_rating
        ]

    if max_price_band is not None:
        restaurants = [
            r for r in restaurants
            if r["price_band"] <= max_price_band
        ]

    if open_only:
        restaurants = [
            r for r in restaurants
            if r["is_open"] is True
        ]

    if diet and diet.strip().lower() in ("vegetarian", "veg"):
        dishes = get_all_dishes()

        veg_restaurant_ids = {
            d["restaurant_id"]
            for d in dishes
            if str(d.get("veg_type", "")).strip().lower() == "veg"
        }

        restaurants = [
            r for r in restaurants
            if r["id"] in veg_restaurant_ids
        ]

    return {
        "total": len(restaurants),
        "restaurants": restaurants
    }


@app.get("/restaurants/{restaurant_id}/menu")
def restaurant_menu(restaurant_id: str):
    restaurant = get_restaurant_by_id(restaurant_id)

    if not restaurant:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found"
        )

    dishes = get_dishes_by_restaurant(restaurant_id)

    return {
        "restaurant": restaurant,
        "total_dishes": len(dishes),
        "menu": dishes
    }


# ---------------- AUTHENTICATION ROUTE ----------------

@app.post("/api/eval/token")
def create_evaluation_token(
    profile: UserProfile,
    db: Session = Depends(get_db)
):
    allowed_diets = ["veg", "jain", "eggetarian", "nonveg"]

    diet = profile.diet.strip().lower()

    if diet not in allowed_diets:
        raise HTTPException(
            status_code=400,
            detail="Diet must be veg, jain, eggetarian or nonveg"
        )

    if profile.budget <= 0:
        raise HTTPException(
            status_code=400,
            detail="Budget must be greater than zero"
        )

    token = secrets.token_urlsafe(32)

    new_user = User(
        token=token,
        diet=diet,
        allergens=profile.allergens,
        city=profile.city.strip(),
        budget=profile.budget
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {
        "message": "User profile created successfully",
        "user_id": new_user.id,
        "token": token,
        "profile": {
            "diet": new_user.diet,
            "allergens": new_user.allergens,
            "city": new_user.city,
            "budget": new_user.budget
        }
    }


# ---------------- USER PROFILE ROUTE ----------------

@app.get("/me")
def get_my_profile(
    current_user: User = Depends(get_current_user)
):
    return {
        "message": "Authentication successful!",
        "user_id": current_user.id,
        "profile": {
            "diet": current_user.diet,
            "allergens": current_user.allergens,
            "city": current_user.city,
            "budget": current_user.budget
        }
    }


# ---------------- CART ROUTES ----------------

app.include_router(cart_router)


# ---------------- ORDER ROUTES ----------------

app.include_router(order_router)

# ---------------- AI CHAT ROUTES ----------------

app.include_router(chat_router)
# ---------------- MCP MOUNT ----------------

app.mount("/mcp", mcp_app)
