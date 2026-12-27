
from sqlalchemy import (
    Column, Integer, String, Float,
    ForeignKey, DateTime
)
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database import Base


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    confirmation_id = Column(String, unique=True, nullable=True)
    status = Column(String, default="PENDING", nullable=False)

    total_amount = Column(Float, nullable=False)

    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=True)

    items = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan"
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)

    dish_id = Column(String, nullable=False)
    restaurant_id = Column(String, nullable=False)
    dish_name = Column(String, nullable=False)

    price = Column(Float, nullable=False)
    quantity = Column(Integer, nullable=False)

    order = relationship("Order", back_populates="items")
