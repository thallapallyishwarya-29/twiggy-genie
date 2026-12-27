
from pydantic import BaseModel
from typing import List, Optional


class UserProfile(BaseModel):
    diet: str
    allergens: List[str] = []
    city: str
    budget: float = 500.0
