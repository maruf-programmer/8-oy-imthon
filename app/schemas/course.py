from datetime import datetime
from typing import List, Optional, Dict
from pydantic import BaseModel, Field

class VideoBase(BaseModel):
    title: str = Field(..., description="Video dars sarlavhasi")
    google_drive_link: str = Field(..., description="Google Drive havolasi")
    is_locked: bool = Field(True, description="Video qulflanganligi (pullik ekanligi)")
    order: int = Field(1, ge=1, description="Videoning tartib raqami")
    price: float = Field(0.0, description="Video alohida sotilsa, uning narxi (ixtiyoriy)")

class VideoCreate(VideoBase):
    pass

class VideoResponse(BaseModel):
    id: int
    course_id: int
    title: str
    google_drive_link: Optional[str] = Field(None, description="Google Drive havolasi (qulflangan bo'lsa yashiriladi)")
    is_locked: bool
    order: int
    price: float

    class Config:
        from_attributes = True

class CourseBase(BaseModel):
    title: str = Field(..., description="Kurs nomi")
    price: float = Field(..., ge=0.0, description="Kurs narxi")
    description: Optional[Dict[str, str]] = Field(
        None, 
        description="Kurs tavsifi (Bo'limlar kalit-qiymat shaklida, masalan: {'Mundarija': '...', 'Talablar': '...'})"
    )

class CourseCreate(CourseBase):
    pass

class CourseUpdate(BaseModel):
    title: Optional[str] = Field(None, description="Yangi kurs nomi")
    price: Optional[float] = Field(None, ge=0.0, description="Yangi kurs narxi")
    description: Optional[Dict[str, str]] = Field(None, description="Yangi kurs tavsifi")
    status: Optional[bool] = Field(None, description="Kurs holati (Faol/Nofaol)")

class TeacherInfoResponse(BaseModel):
    id: int
    specialty: str
    experience_years: int
    age: Optional[int] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    bio: Optional[str] = None
    telegram_username: Optional[str] = None
    full_name: Optional[str] = None

    class Config:
        from_attributes = True

class CourseResponse(CourseBase):
    id: int
    teacher_id: int
    status: bool
    created_at: datetime
    videos: List[VideoResponse] = []
    teacher: Optional[TeacherInfoResponse] = None

    class Config:
        from_attributes = True
