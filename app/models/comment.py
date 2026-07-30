from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database.connection import Base

class Comment(Base):
    """
    Video ostidagi izohlar (kommentariyalar) va ularga javoblar (reply) modeli.
    parent_comment_id orqali ierarxik tizim o'rnatiladi.
    """
    __tablename__ = "comments"

    id = Column(Integer, primary_key=True, index=True)
    video_id = Column(Integer, ForeignKey("videos.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    text = Column(String, nullable=False)
    parent_comment_id = Column(Integer, ForeignKey("comments.id", ondelete="CASCADE"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Aloqalar (Relationships)
    video = relationship("Video", back_populates="comments")
    user = relationship("User", back_populates="comments")
    
    # O'z-o'ziga bog'liqlik (Javob yozish tizimi uchun)
    parent = relationship("Comment", remote_side=[id], back_populates="replies")
    replies = relationship("Comment", back_populates="parent", cascade="all, delete")

