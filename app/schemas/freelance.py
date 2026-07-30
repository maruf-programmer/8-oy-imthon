from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator

class FreelanceVacancyCreate(BaseModel):
    client_name: Optional[str] = Field(None, description="E'lon beruvchi mijoz ismi (ixtiyoriy)")
    phone: str = Field(..., description="Aloqa uchun telefon raqami")
    telegram_username: Optional[str] = Field(None, description="Telegram manzili (ixtiyoriy)")
    description: str = Field(..., description="Ish haqida batafsil ma'lumot, talablar")
    price: str = Field("kelishamiz", description="Ish haqi (Matn yoki raqam ko'rinishida)")

class FreelanceVacancyResponse(FreelanceVacancyCreate):
    id: int
    user_id: int
    created_at: datetime

    class Config:
        from_attributes = True


class FreelanceCVCreate(BaseModel):
    full_name: str = Field(..., description="Foydalanuvchining to'liq ismi (ism-familiya)")
    age: int = Field(..., ge=16, description="Yoshi (kamida 16 yosh)")
    phone: str = Field(..., description="Aloqa uchun telefon raqami")
    telegram_username: Optional[str] = Field(None, description="Telegram foydalanuvchi nomi")
    specialty: str = Field(..., description="Sohasi (masalan: Python Backend Developer)")
    expected_salary: str = Field(..., description="Kutilayotgan oylik maosh yoki ish haqi")
    previous_work: Optional[str] = Field(None, description="Oldingi ish joylari yoki tajribalari haqida matn")
    experience: str = Field(..., description="Tajribasi (Tanlov: 'Tajriba yo'q', '6 oy', '1 yil', '2 yil', '3 yil')")

    @field_validator("experience")
    def validate_experience(cls, v):
        allowed = ["Tajriba yo'q", "6 oy", "1 yil", "2 yil", "3 yil"]
        if v not in allowed:
            raise ValueError(f"Tajriba muddati quyidagilardan biri bo'lishi kerak: {', '.join(allowed)}")
        return v

class FreelanceCVResponse(FreelanceCVCreate):
    id: int
    user_id: int
    created_at: datetime

    class Config:
        from_attributes = True
