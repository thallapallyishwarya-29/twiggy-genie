
import os
import httpx

from mcp.server.fastmcp import FastMCP, Context

from app.database import SessionLocal
from app.user import User
from app.data_loader import (
    get_all_dishes,
    get_dishes_by_restaurant
)


# ---------------- MCP SERVER ----------------

API_BASE_URL = os.getenv(
    "TWIGGY_API_BASE_URL",
    "http://127.0.0.1:8000"
)

mcp = FastMCP(
    "Twiggy Genie",
    stateless_http=True,
    json_response=True,
    streamable_http_path="/"
)


# ---------------- USER AUTHENTICATION ----------------

def get_user_profile(ctx: Context):
    """Authenticate the user and retrieve their saved profile."""

    request = ctx.request_context.request

    if request is None:
        raise ValueError("Authentication request is unavailable")

    authorization = request.headers.get("authorization", "")

    if not authorization.startswith("Bearer "):
        raise ValueError("Bearer token required")

    token = authorization[7:].strip()

    if not token:
        raise ValueError("Bearer token is empty")

    db = SessionLocal()

    try:
        user = db.query(User).filter(User.token == token).first()

        if user is None:
            raise ValueError("Invalid authentication token")

        # Return only the fields needed for filtering.
        return {
            "diet": user.diet,
            "allergens": user.allergens or [],
            "city": user.city
        }

    finally:
        db.close()


def get_user_token(ctx: Context) -> str:
    """Validate the Bearer token and return it."""

    profile = get_user_profile(ctx)

    request = ctx.request_context.request
    authorization = request.headers.get("authorization", "")

    return authorization[7:].strip()


# ---------------- DIETARY FILTERING ----------------

def normalize_allergen(value):
    """Normalize allergen names for comparison."""

    return str(value).strip().lower().replace("-", "_").replace(" ", "_")


def is_dish_suitable(dish: dict, profile: dict) -> bool:
    """Check whether a dish matches the user's dietary profile."""

    diet = str(profile.get("diet", "")).strip().lower()

    veg_type = str(
        dish.get("veg_type", "")
    ).strip().lower()

    # Dietary restrictions
    if diet == "veg" and veg_type != "veg":
        return False

    if diet == "jain":
        if veg_type != "veg":
            return False

        if dish.get("jain_friendly") is not True:
            return False

    if diet == "eggetarian":
        if veg_type not in ("veg", "egg"):
            return False

    if diet == "nonveg":
        if veg_type not in ("veg", "egg", "nonveg"):
            return False

    # Allergen restrictions
    user_allergens = {
        normalize_allergen(a)
        for a in (profile.get("allergens") or [])
    }

    dish_allergens = {
        normalize_allergen(a)
        for a in (dish.get("allergens") or [])
    }

    if user_allergens.intersection(dish_allergens):
        return False

    return True


# ---------------- ASYNC BACKEND HELPER ----------------

async def call_backend(
    ctx: Context,
    method: str,
    path: str,
    params: dict | None = None
) -> dict:
    """Call the FastAPI backend asynchronously."""

    token = get_user_token(ctx)

    headers = {
        "Authorization": f"Bearer {token}"
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.request(
                method=method,
                url=f"{API_BASE_URL}{path}",
                headers=headers,
                params=params
            )

        if response.is_error:
            try:
                detail = response.json().get(
                    "detail",
                    response.text
                )
            except ValueError:
                detail = response.text

            raise ValueError(
                f"Backend error ({response.status_code}): {detail}"
            )

        return response.json()

    except httpx.RequestError as error:
        raise RuntimeError(
            f"Could not connect to Twiggy Genie backend: {error}"
        )


# ---------------- MCP TOOL 1 ----------------

@mcp.tool()
async def search_restaurants(
    city: str,
    diet: str = "",
    cuisine: str = "",
    ctx: Context = None
) -> dict:
    """Search restaurants and show only those with suitable dishes.

    The authenticated user's saved diet and allergens always take priority.
    """

    profile = get_user_profile(ctx)

    params = {"city": city}

    if cuisine:
        params["cuisine"] = cuisine

    result = await call_backend(
        ctx,
        "GET",
        "/restaurants",
        params=params
    )

    all_dishes = get_all_dishes()

    suitable_restaurant_ids = {
        dish["restaurant_id"]
        for dish in all_dishes
        if is_dish_suitable(dish, profile)
    }

    restaurants = [
        restaurant
        for restaurant in result.get("restaurants", [])
        if restaurant["id"] in suitable_restaurant_ids
    ]

    return {
        "total": len(restaurants),
        "restaurants": restaurants,
        "applied_diet": profile["diet"],
        "allergen_exclusions": profile["allergens"]
    }


# ---------------- MCP TOOL 2 ----------------

@mcp.tool()
async def get_menu(restaurant_id: str, ctx: Context) -> dict:
    """Get a restaurant menu filtered by the user's diet and allergens."""

    profile = get_user_profile(ctx)

    result = await call_backend(
        ctx,
        "GET",
        f"/restaurants/{restaurant_id}/menu"
    )

    menu = result.get("menu", [])

    suitable_menu = [
        dish
        for dish in menu
        if is_dish_suitable(dish, profile)
    ]

    return {
        "restaurant": result.get("restaurant"),
        "total_dishes": len(suitable_menu),
        "menu": suitable_menu,
        "applied_diet": profile["diet"],
        "allergen_exclusions": profile["allergens"]
    }


# ---------------- MCP TOOL 3 ----------------

@mcp.tool()
async def add_to_cart(
    dish_id: str,
    quantity: int,
    ctx: Context
) -> dict:
    """Add a suitable dish to the authenticated user's cart."""

    profile = get_user_profile(ctx)

    dish = next(
        (d for d in get_all_dishes() if d["id"] == dish_id),
        None
    )

    if dish is None:
        raise ValueError("Dish not found")

    if not is_dish_suitable(dish, profile):
        raise ValueError(
            "This dish does not match your saved dietary or allergen restrictions."
        )

    if quantity <= 0:
        raise ValueError("Quantity must be greater than zero")

    return await call_backend(
        ctx,
        "POST",
        "/cart/add",
        params={
            "dish_id": dish_id,
            "quantity": quantity
        }
    )


# ---------------- MCP TOOL 4 ----------------

@mcp.tool()
async def view_cart(ctx: Context) -> dict:
    """View the authenticated user's shopping cart."""

    return await call_backend(
        ctx,
        "GET",
        "/cart/"
    )


# ---------------- MCP TOOL 5 ----------------

@mcp.tool()
async def preview_order(ctx: Context) -> dict:
    """Preview the cart and generate an order confirmation ID."""

    return await call_backend(
        ctx,
        "POST",
        "/orders/preview"
    )



# ---------------- MCP TOOL 6 ----------------

@mcp.tool()
async def place_order(
    confirmation_id: str,
    confirmed: bool,
    confirm_large_order: bool = False,
    ctx: Context = None
) -> dict:
    """Place an order only after explicit user confirmation.

    Orders above Rs. 2000 require additional confirmation.
    """

    if confirmed is not True:
        raise ValueError(
            "Explicit user confirmation is required."
        )

    return await call_backend(
        ctx,
        "POST",
        "/orders/place",
        params={
            "confirmation_id": confirmation_id,
            "confirmed": confirmed,
            "confirm_large_order": confirm_large_order
        }
    )



# ---------------- MCP TOOL 7 ----------------

@mcp.tool()
async def track_order(order_id: int, ctx: Context) -> dict:
    """Track an order belonging to the authenticated user."""

    return await call_backend(
        ctx,
        "GET",
        f"/orders/track/{order_id}"
    )


# ---------------- MCP TOOL 8 ----------------

@mcp.tool()
async def cancel_order(order_id: int, ctx: Context) -> dict:
    """Cancel an order belonging to the authenticated user."""

    return await call_backend(
        ctx,
        "POST",
        f"/orders/cancel/{order_id}"
    )


# ---------------- RUN MCP SERVER ----------------

if __name__ == "__main__":
    mcp.run(transport="streamable-http")
