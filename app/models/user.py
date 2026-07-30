from datetime import datetime
from sqlalchemy import Column, Integer, String, Boolean, DateTime, JSON, ForeignKey
from sqlalchemy.orm import relationship
from app.database.connection import Base

class User(Base):
    """
    Foydalanuvchilar modeli.
    Rollar: 'user' (oddiy foydalanuvchi), 'teacher' (o'qituvchi), 'freelancer' (ish izlovchi), 'superadmin' (admin)
    Bir userda bir vaqtning o'zida bir nechta rol bo'lishi mumkin.
    """
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    email = Column(String, unique=True, index=True, nullable=True)
    phone = Column(String, unique=True, index=True, nullable=True)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=False)

    roles = Column(JSON, default=list)  # Masalan: ["user", "teacher"]
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Aloqalar (Relationships)
    teacher_profile = relationship("TeacherProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    purchases = relationship("Purchase", back_populates="user", cascade="all, delete")
    comments = relationship("Comment", back_populates="user", cascade="all, delete")
    vacancies = relationship("FreelanceVacancy", back_populates="user", cascade="all, delete")
    cv = relationship("FreelanceCV", back_populates="user", uselist=False, cascade="all, delete-orphan")


class TeacherProfile(Base):
    """
    O'qituvchining qo'shimcha ma'lumotlari profili.
    Foydalanuvchi 'Kurs sotish' tugmasini bosganda to'ldiriladi va rolga 'teacher' qo'shiladi.
    """
    __tablename__ = "teacher_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    age = Column(Integer, nullable=False)
    specialty = Column(String, nullable=False)  # Masalan: "Python Backend Developer"
    experience_years = Column(Integer, nullable=False)
    phone = Column(String, nullable=False)
    address = Column(String, nullable=False)
    telegram_username = Column(String, nullable=True)
    bio = Column(String, nullable=True)

    # Aloqalar (Relationships)
    user = relationship("User", back_populates="teacher_profile")
    courses = relationship("Course", back_populates="teacher", cascade="all, delete-orphan")

    @property
    def full_name(self):
        return self.user.full_name if self.user else ""
