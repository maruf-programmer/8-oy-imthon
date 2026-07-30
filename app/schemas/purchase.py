from datetime import datetime
from pydantic import BaseModel, Field

class PurchaseResponse(BaseModel):
    id: int
    user_id: int
    course_id: int
    price: float
    payment_status: str
    purchase_date: datetime

    class Config:
        from_attributes = True
