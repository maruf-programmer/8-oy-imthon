from datetime import datetime
from sqlalchemy import Column, Integer, Float, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database.connection import Base

class Purchase(Base):
    """
    Kurs xaridlari modeli. Foydalanuvchilar qaysi kurslarni qachon va qancha narxda
    sotib olganini qayd etadi.
    """
    __tablename__ = "purchases"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    course_id = Column(Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False)
    price = Column(Float, nullable=False)  # Sotib olingan vaqtdagi narx
    payment_status = Column(String, default="completed")  # 'pending', 'completed', 'failed'
    purchase_date = Column(DateTime, default=datetime.utcnow)

    # Aloqalar (Relationships)
    user = relationship("User", back_populates="purchases")
    course = relationship("Course", back_populates="purchases")
