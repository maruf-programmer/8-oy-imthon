from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.database.connection import Base

class Course(Base):
    """
    Kurslar modeli. O'qituvchi tomonidan yaratiladi.
    description maydoni JSON ko'rinishida bo'limlarni saqlashi mumkin.
    """
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    teacher_id = Column(Integer, ForeignKey("teacher_profiles.id", ondelete="CASCADE"), nullable=False)
    title = Column(String, nullable=False)
    price = Column(Float, default=0.0)  # Kurs narxi
    description = Column(JSON, nullable=True)  # Izohlar (oynachalar/bo'limlar shaklida, masalan: {"Mundarija": "...", "Talablar": "..."})
    status = Column(Boolean, default=True)  # Faol / Nofaol
    created_at = Column(DateTime, default=datetime.utcnow)

    # Aloqalar (Relationships)
    teacher = relationship("TeacherProfile", back_populates="courses")
    videos = relationship("Video", back_populates="course", cascade="all, delete-orphan")
    purchases = relationship("Purchase", back_populates="course", cascade="all, delete")


class Video(Base):
    """
    Kurs tarkibidagi videolar.
    is_locked = True bo'lsa faqat kursni sotib olgandan keyin ko'rish mumkin.
    Bitta kursda kamida 3 ta locked va 2 ta public video bo'lishi talab etiladi.
    """
    __tablename__ = "videos"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id", ondelete="CASCADE"), nullable=False)
    title = Column(String, nullable=False)
    google_drive_link = Column(String, nullable=False)
    is_locked = Column(Boolean, default=True)  # True = Pullik/Qulflangan, False = Ochiq/Bepul
    order = Column(Integer, default=1)  # Tartib raqami (1, 2, 3...)
    price = Column(Float, default=0.0)  # Video alohida sotilsa, uning narxi (ixtiyoriy)

    # Aloqalar (Relationships)
    course = relationship("Course", back_populates="videos")
    comments = relationship("Comment", back_populates="video", cascade="all, delete-orphan")
