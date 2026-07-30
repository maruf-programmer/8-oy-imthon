from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field

class CommentCreate(BaseModel):
    video_id: int = Field(..., description="Izoh yozilayotgan video ID raqami")
    text: str = Field(..., description="Izoh matni")
    parent_comment_id: Optional[int] = Field(None, description="Javob berilayotgan izohning ID-si (Reply tizimi uchun)")

class CommentUser(BaseModel):
    full_name: str

    class Config:
        from_attributes = True

class CommentResponse(BaseModel):
    id: int
    video_id: int
    user_id: int
    text: str
    parent_comment_id: Optional[int] = None
    created_at: datetime
    user: CommentUser
    replies: List["CommentResponse"] = []

    class Config:
        from_attributes = True
