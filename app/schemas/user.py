from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field, EmailStr

class UserBase(BaseModel):
    username: str = Field(..., description="Foydalanuvchi nomi (username)")
    full_name: str = Field(..., description="Foydalanuvchi ism-familiyasi")
    email: Optional[EmailStr] = Field(None, description="Foydalanuvchi elektron pochtasi (ixtiyoriy)")
    phone: Optional[str] = Field(None, description="Telefon raqami (ixtiyoriy)")

class UserCreate(BaseModel):
    username: Optional[str] = Field(None, description="Foydalanuvchi nomi (ixtiyoriy)")
    full_name: str = Field(..., description="Foydalanuvchi ism-familiyasi")
    email: Optional[EmailStr] = Field(None, description="Foydalanuvchi elektron pochtasi (ixtiyoriy)")
    phone: Optional[str] = Field(None, description="Telefon raqami (ixtiyoriy)")
    password: Optional[str] = Field(None, description="Akkaunt paroli (ixtiyoriy)")

class UserRegisterResponse(BaseModel):
    id: int
    username: str
    full_name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    generated_username: str
    generated_password: str

class UserLogin(BaseModel):
    username: str = Field(..., description="Foydalanuvchi nomi (username)")
    password: str = Field(..., description="Akkaunt paroli")

class UserUpdate(BaseModel):
    username: Optional[str] = Field(None, description="Yangi foydalanuvchi nomi")
    full_name: Optional[str] = Field(None, description="Yangi ism-familiya")
    email: Optional[EmailStr] = Field(None, description="Yangi elektron pochta")
    phone: Optional[str] = Field(None, description="Yangi telefon raqami")
    password: Optional[str] = Field(None, description="Yangi parol (kamida 6 ta belgi)")


class TeacherProfileCreate(BaseModel):
    age: int = Field(..., ge=18, description="O'qituvchining yoshi (kamida 18)")
    specialty: str = Field(..., description="Mutaxassisligi (masalan: Python Backend Developer)")
    experience_years: int = Field(..., ge=0, description="Ish staji (yil hisobida)")
    phone: str = Field(..., description="Aloqa uchun telefon raqami")
    address: str = Field(..., description="Manzili")
    telegram_username: Optional[str] = Field(None, description="Telegram foydalanuvchi nomi")
    bio: Optional[str] = Field(None, description="O'qituvchi haqida batafsil izoh")

class TeacherProfileResponse(TeacherProfileCreate):
    id: int
    user_id: int

    class Config:
        from_attributes = True

class TeacherCourseInfo(BaseModel):
    id: int
    title: str
    price: float
    status: bool

    class Config:
        from_attributes = True

class TeacherPublicResponse(BaseModel):
    id: int
    user_id: int
    full_name: str
    age: int
    specialty: str
    experience_years: int
    phone: str
    address: str
    telegram_username: Optional[str] = None
    bio: Optional[str] = None
    courses: List[TeacherCourseInfo] = []

    class Config:
        from_attributes = True

class UserResponse(UserBase):
    id: int
    roles: List[str] = Field(default_list=[])
    is_active: bool
    created_at: datetime
    teacher_profile: Optional[TeacherProfileResponse] = None

    class Config:
        from_attributes = True

class UserUpdateResponse(BaseModel):
    user: UserResponse
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    token_type: Optional[str] = None

class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"

class TokenRefreshRequest(BaseModel):
    refresh_token: str
