from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from app.database.connection import Base

class FreelanceVacancy(Base):
    """
    Mijozlar tomonidan joylashtiriladigan ish e'lonlari (Vakansiyalar) modeli.
    """
    __tablename__ = "freelance_vacancies"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    client_name = Column(String, nullable=True)  # Buyurtmachi ismi (ixtiyoriy)
    phone = Column(String, nullable=False)       # Bog'lanish uchun telefon
    telegram_username = Column(String, nullable=True)  # Telegram username
    description = Column(Text, nullable=False)   # Ish haqida batafsil ma'lumot
    price = Column(String, default="kelishamiz")  # Ish haqi (Matn yoki son shaklida)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Aloqalar (Relationships)
    user = relationship("User", back_populates="vacancies")


class FreelanceCV(Base):
    """
    Mutaxassislar (Freelancerlar) rezyumelari (CV) modeli.
    Har bir foydalanuvchida faqat bitta faol CV bo'lishi mumkin (unique=True user_id uchun).
    """
    __tablename__ = "freelance_cvs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    full_name = Column(String, nullable=False)
    age = Column(Integer, nullable=False)
    phone = Column(String, nullable=False)
    telegram_username = Column(String, nullable=True)
    specialty = Column(String, nullable=False)       # Soha/mutaxassislik (Masalan: Python Developer)
    expected_salary = Column(String, nullable=False) # Kutilayotgan oylik (Masalan: $500 yoki 6,000,000 so'm)
    previous_work = Column(Text, nullable=True)      # Oldingi ish joyi yoki portfoliosi
    experience = Column(String, nullable=False)       # Tajriba: "Tajriba yo'q", "6 oy", "1 yil", "2 yil", "3 yil"
    created_at = Column(DateTime, default=datetime.utcnow)

    # Aloqalar (Relationships)
    user = relationship("User", back_populates="cv")
