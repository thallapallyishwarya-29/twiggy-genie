
import secrets
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.auth import get_current_user
from app.user import User
from app.cart import Cart
from app.order import Order, OrderItem
from app.data_loader import get_all_dishes


router = APIRouter(prefix="/orders", tags=["Orders"])


# Normalize allergen names for comparison
def normalize_allergen(value):
    return str(value).strip().lower().replace("-", "_").replace(" ", "_")


# Check whether a dish matches the user's dietary profile
def is_dish_suitable(dish, user):

    diet = (user.diet or "").lower().strip()
    dish_type = (dish.get("veg_type") or "").lower().strip()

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


# PREVIEW ORDER
@router.post("/preview")
def preview_order(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    cart = db.query(Cart).filter(
        Cart.user_id == current_user.id
    ).first()

    if not cart or not cart.items:
        raise HTTPException(
            status_code=400,
            detail="Your cart is empty"
        )

    # Recheck every cart item against the current profile
    all_dishes = get_all_dishes()
    dish_lookup = {
        dish["id"]: dish
        for dish in all_dishes
    }

    for item in cart.items:

        dish = dish_lookup.get(item.dish_id)

        if not dish:
            raise HTTPException(
                status_code=400,
                detail=f"Dish {item.dish_id} is no longer available."
            )

        if not is_dish_suitable(dish, current_user):
            raise HTTPException(
                status_code=403,
                detail=(
                    f"{item.dish_name} does not match your "
                    "dietary preference or allergen restrictions."
                )
            )

        if item.quantity <= 0:
            raise HTTPException(
                status_code=400,
                detail="Invalid item quantity in cart."
            )

    total = sum(
        item.price * item.quantity
        for item in cart.items
    )

    confirmation_id = secrets.token_urlsafe(24)

    order = Order(
        user_id=current_user.id,
        confirmation_id=confirmation_id,
        status="PENDING",
        total_amount=round(total, 2),
        expires_at=datetime.utcnow() + timedelta(minutes=10)
    )

    db.add(order)
    db.flush()

    for item in cart.items:
        order_item = OrderItem(
            order_id=order.id,
            dish_id=item.dish_id,
            restaurant_id=item.restaurant_id,
            dish_name=item.dish_name,
            price=item.price,
            quantity=item.quantity
        )
        db.add(order_item)

    db.commit()
    db.refresh(order)

    return {
        "message": "Order preview generated successfully",
        "order_id": order.id,
        "items": [
            {
                "dish_name": item.dish_name,
                "quantity": item.quantity,
                "price": item.price,
                "subtotal": round(item.price * item.quantity, 2)
            }
            for item in cart.items
        ],
        "total_amount": round(total, 2),
        "confirmation_id": confirmation_id,
        "expires_at": order.expires_at.isoformat(),
        "status": order.status,
        "requires_extra_confirmation": total > 2000,
        "message_to_user": "Please review and explicitly confirm before placing your order."
    }


# PLACE ORDER
@router.post("/place")
def place_order(
    confirmation_id: str,
    confirmed: bool = False,
    confirm_large_order: bool = False,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    # Require an explicit confirmation from the calling UI
    if confirmed is not True:
        raise HTTPException(
            status_code=400,
            detail="Explicit order confirmation is required."
        )

    order = db.query(Order).filter(
        Order.confirmation_id == confirmation_id,
        Order.user_id == current_user.id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Invalid confirmation ID"
        )

    if not order.expires_at or order.expires_at <= datetime.utcnow():
        raise HTTPException(
            status_code=400,
            detail="Confirmation ID has expired. Please preview your order again."
        )

    if order.status != "PENDING":
        raise HTTPException(
            status_code=400,
            detail="This order has already been placed or processed."
        )

    # Orders above Rs. 2000 require an additional confirmation
    if order.total_amount > 2000 and confirm_large_order is not True:
        raise HTTPException(
            status_code=400,
            detail="This order exceeds Rs. 2000. Additional confirmation is required."
        )

    order.status = "PLACED"

    cart = db.query(Cart).filter(
        Cart.user_id == current_user.id
    ).first()

    if cart:
        cart.items.clear()

    db.commit()
    db.refresh(order)

    return {
        "message": "Order placed successfully!",
        "order_id": order.id,
        "status": order.status,
        "total_amount": order.total_amount
    }


# TRACK ORDER
@router.get("/track/{order_id}")
def track_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == current_user.id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    return {
        "order_id": order.id,
        "status": order.status,
        "total_amount": order.total_amount,
        "created_at": order.created_at.isoformat()
    }


# CANCEL ORDER
@router.post("/cancel/{order_id}")
def cancel_order(
    order_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):

    order = db.query(Order).filter(
        Order.id == order_id,
        Order.user_id == current_user.id
    ).first()

    if not order:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    if order.status in ["DELIVERED", "CANCELLED"]:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot cancel an order with status {order.status}"
        )

    order.status = "CANCELLED"

    db.commit()
    db.refresh(order)

    return {
        "message": "Order cancelled successfully",
        "order_id": order.id,
        "status": order.status
    }
