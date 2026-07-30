from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.database.connection import get_db
from app.models.freelance import FreelanceVacancy, FreelanceCV
from app.models.user import User
from app.schemas.freelance import FreelanceVacancyCreate, FreelanceVacancyResponse, FreelanceCVCreate, FreelanceCVResponse
from app.core.security import get_current_user

router = APIRouter(prefix="/api/freelance", tags=["Freelance (Ish e'lonlari va CV)"])

# VAKANSIYALAR (ISH BERUVCHI TOMONIDAN) ENDPOINTLARI
@router.post("/vacancies", response_model=FreelanceVacancyResponse, status_code=status.HTTP_201_CREATED, summary="Yangi ish e'loni (Vakansiya) joylash")
async def create_vacancy(
    vacancy_in: FreelanceVacancyCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Tizimda yangi vakansiya (ish e'loni) yaratish. Buni istalgan tizim foydalanuvchisi qila oladi.
    """
    db_vacancy = FreelanceVacancy(
        user_id=current_user.id,
        client_name=vacancy_in.client_name or current_user.full_name,
        phone=vacancy_in.phone,
        telegram_username=vacancy_in.telegram_username,
        description=vacancy_in.description,
        price=vacancy_in.price
    )
    db.add(db_vacancy)
    await db.commit()
    await db.refresh(db_vacancy)
    return db_vacancy


@router.get("/vacancies", response_model=List[FreelanceVacancyResponse], summary="Barcha ish e'lonlarini olish (Filtrlar bilan)")
async def get_vacancies(
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    Platformadagi barcha ish e'lonlari ro'yxatini yuklaydi.
    `search` parametri orqali ish tavsifidan qidirish mumkin.
    """
    query = select(FreelanceVacancy)
    if search:
        query = query.where(FreelanceVacancy.description.ilike(f"%{search}%"))
    query = query.order_by(FreelanceVacancy.created_at.desc())
    
    result = await db.execute(query)
    return result.scalars().all()


# CV / REZYUMELAR (FRILANSERLAR TOMONIDAN) ENDPOINTLARI
@router.post("/cv", response_model=FreelanceCVResponse, summary="Rezyume (CV) yaratish yoki yangilash")
async def create_or_update_cv(
    cv_in: FreelanceCVCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Foydalanuvchi o'z rezyumesini to'ldiradi. 
    Bu amal bajarilganda, foydalanuvchi profiliga avtomatik ravishda 'freelancer' roli qo'shiladi.
    Agar foydalanuvchining CVsi avval mavjud bo'lsa, u yangilanadi.
    """
    # Avval CV mavjudligini tekshiramiz
    query = select(FreelanceCV).where(FreelanceCV.user_id == current_user.id)
    result = await db.execute(query)
    db_cv = result.scalars().first()

    if db_cv:
        # Mavjud rezyumeni yangilash
        db_cv.full_name = cv_in.full_name
        db_cv.age = cv_in.age
        db_cv.phone = cv_in.phone
        db_cv.telegram_username = cv_in.telegram_username
        db_cv.specialty = cv_in.specialty
        db_cv.expected_salary = cv_in.expected_salary
        db_cv.previous_work = cv_in.previous_work
        db_cv.experience = cv_in.experience
    else:
        # Yangi rezyume yaratish
        db_cv = FreelanceCV(
            user_id=current_user.id,
            full_name=cv_in.full_name,
            age=cv_in.age,
            phone=cv_in.phone,
            telegram_username=cv_in.telegram_username,
            specialty=cv_in.specialty,
            expected_salary=cv_in.expected_salary,
            previous_work=cv_in.previous_work,
            experience=cv_in.experience
        )
        db.add(db_cv)

    # Foydalanuvchi roliga 'freelancer' qo'shish
    roles_list = list(current_user.roles or [])
    if "freelancer" not in roles_list:
        roles_list.append("freelancer")
        current_user.roles = roles_list
        db.add(current_user)

    await db.commit()
    await db.refresh(db_cv)
    return db_cv


@router.get("/cvs", response_model=List[FreelanceCVResponse], summary="Barcha rezyumelarni (CV) olish (Filtrlar bilan)")
async def get_cvs(
    specialty: Optional[str] = None,
    experience: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    Platformadagi freelancer rezyumelari ro'yxatini yuklaydi.
    `specialty` (mutaxassislik) va `experience` (tajriba) bo'yicha filtrlash imkoni mavjud.
    """
    query = select(FreelanceCV)
    if specialty:
        query = query.where(FreelanceCV.specialty.ilike(f"%{specialty}%"))
    if experience:
        query = query.where(FreelanceCV.experience == experience)
    query = query.order_by(FreelanceCV.created_at.desc())

    result = await db.execute(query)
    return result.scalars().all()


@router.get("/cv/me", response_model=FreelanceCVResponse, summary="Shaxsiy rezyumemni olish")
async def get_my_cv(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Tizimga kirgan foydalanuvchining shaxsiy rezyumesini qaytaradi.
    """
    query = select(FreelanceCV).where(FreelanceCV.user_id == current_user.id)
    result = await db.execute(query)
    cv = result.scalars().first()

    if not cv:
        raise HTTPException(status_code=404, detail="Siz hali rezyume yaratmagansiz.")
    return cv
