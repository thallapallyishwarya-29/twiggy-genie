
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import get_current_user
from app.user import User
from app.cart import Cart, CartItem
from app.data_loader import get_all_dishes


router = APIRouter(prefix="/cart", tags=["Cart"])


# NORMALIZE ALLERGEN NAMES
def normalize_allergen(value):
    return str(value).strip().lower().replace("-", "_").replace(" ", "_")


# CHECK WHETHER A DISH MATCHES THE USER'S PROFILE
def is_dish_suitable(dish, user):

    diet = (user.diet or "").lower().strip()
    dish_type = (dish.get("veg_type") or "").lower().strip()

    # Dietary restrictions
    if diet == "veg" and dish_type != "veg":
        return False

    if diet == "jain":
        if dish_type != "veg" or dish.get("jain_friendly") is not True:
            return False

    if diet == "eggetarian" and dish_type not in ["veg", "egg"]:
        return False

    if diet == "nonveg" and dish_type not in ["veg", "egg", "nonveg"]:
        return False

    if diet not in ["veg", "jain", "eggetarian", "nonveg"]:
        return False

    # Allergen restrictions
    user_allergens = {
        normalize_allergen(a)
        for a in (user.allergens or [])
    }

    dish_allergens = {
        normalize_allergen(a)
        for a in (dish.get("allergens") or [])
    }

    if user_allergens.intersection(dish_allergens):
        return False

    return True


# ADD FOOD TO CART
@router.post("/add")
def add_to_cart(
    dish_id: str,
    quantity: int = 1,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    if quantity <= 0:
        raise HTTPException(
            status_code=400,
            detail="Quantity must be greater than zero"
        )

    dishes = get_all_dishes()

    dish = next(
        (d for d in dishes if d["id"] == dish_id),
        None
    )

    if not dish:
        raise HTTPException(
            status_code=404,
            detail="Dish not found"
        )

    # IMPORTANT: Backend dietary and allergen protection
    if not is_dish_suitable(dish, current_user):
        raise HTTPException(
            status_code=403,
            detail=(
                "This dish cannot be added because it does not "
                "match your dietary preference or contains "
                "an allergen listed in your profile."
            )
        )

    restaurant = dish.get("restaurant_id")

    cart = db.query(Cart).filter(
        Cart.user_id == current_user.id
    ).first()

    if not cart:
        cart = Cart(user_id=current_user.id)
        db.add(cart)
        db.commit()
        db.refresh(cart)

    item = db.query(CartItem).filter(
        CartItem.cart_id == cart.id,
        CartItem.dish_id == dish_id
    ).first()

    if item:
        item.quantity += quantity
    else:
        item = CartItem(
            cart_id=cart.id,
            dish_id=dish["id"],
            restaurant_id=restaurant,
            dish_name=dish["name"],
            price=dish["price"],
            quantity=quantity
        )
        db.add(item)

    db.commit()

    return {
        "message": "Item added to cart successfully",
        "dish_name": dish["name"],
        "quantity": quantity
    }


# VIEW CART
@router.get("/")
def view_cart(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    cart = db.query(Cart).filter(
        Cart.user_id == current_user.id
    ).first()

    if not cart:
        return {
            "items": [],
            "total": 0
        }

    items = []
    total = 0

    for item in cart.items:
        subtotal = item.price * item.quantity
        total += subtotal

        items.append({
            "dish_id": item.dish_id,
            "dish_name": item.dish_name,
            "restaurant_id": item.restaurant_id,
            "price": item.price,
            "quantity": item.quantity,
            "subtotal": round(subtotal, 2)
        })

    return {
        "items": items,
        "total": round(total, 2)
    }
