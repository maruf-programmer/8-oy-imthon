import app.database.base
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from app.database.connection import get_db
from app.models.user import User, TeacherProfile
from app.schemas.user import UserResponse, UserUpdate, TeacherProfileCreate, TeacherProfileResponse, UserUpdateResponse, TeacherPublicResponse
from app.core.security import get_current_user, get_password_hash, create_access_token, create_refresh_token

router = APIRouter(prefix="/api/users", tags=["Foydalanuvchilar va Profillar"])

@router.get("/teachers", response_model=List[TeacherPublicResponse], summary="Barcha o'qituvchilar ro'yxatini olish")
async def get_teachers(db: AsyncSession = Depends(get_db)):
    """
    Tizimdagi barcha o'qituvchilar ro'yxatini ularning ismi-familiyasi va o'quv kurslari bilan qaytaradi.
    """
    query = select(TeacherProfile).options(
        selectinload(TeacherProfile.user),
        selectinload(TeacherProfile.courses)
    )
    result = await db.execute(query)
    teachers = result.scalars().all()

    response_teachers = []
    for t in teachers:
        response_teachers.append({
            "id": t.id,
            "user_id": t.user_id,
            "full_name": t.user.full_name if t.user else "",
            "age": t.age,
            "specialty": t.specialty,
            "experience_years": t.experience_years,
            "phone": t.phone,
            "address": t.address,
            "telegram_username": t.telegram_username,
            "bio": t.bio,
            "courses": t.courses or []
        })
    return response_teachers

@router.get("/me", response_model=UserResponse, summary="Hozirgi foydalanuvchi ma'lumotlarini olish")
async def get_me(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    """
    Tizimga kirgan foydalanuvchining shaxsiy ma'lumotlarini va profillarini yuklaydi.
    """
    # Foydalanuvchi ma'lumotlarini o'qituvchi profili bilan birga yuklaymiz
    query = select(User).options(selectinload(User.teacher_profile)).where(User.id == current_user.id)
    result = await db.execute(query)
    user = result.scalars().first()
    return user


@router.put("/me", response_model=UserUpdateResponse, summary="Foydalanuvchi ma'lumotlarini tahrirlash")
async def update_me(
    user_in: UserUpdate, 
    current_user: User = Depends(get_current_user), 
    db: AsyncSession = Depends(get_db)
):
    """
    Ism-familiya, username, email, telefon raqami yoki parolni tahrirlash.
    """
    username_changed = False
    
    # Username o'zgarishini tekshiramiz
    if user_in.username and user_in.username != current_user.username:
        query = select(User).where(User.username == user_in.username)
        result = await db.execute(query)
        if result.scalars().first():
            raise HTTPException(status_code=400, detail="Ushbu foydalanuvchi nomi (username) band.")
        current_user.username = user_in.username
        username_changed = True

    # Telefon raqamini tekshiramiz
    if user_in.phone and user_in.phone != current_user.phone:
        query = select(User).where(User.phone == user_in.phone)
        result = await db.execute(query)
        if result.scalars().first():
            raise HTTPException(status_code=400, detail="Ushbu telefon raqami band.")
        current_user.phone = user_in.phone

    if user_in.full_name is not None:
        current_user.full_name = user_in.full_name
    if user_in.email is not None:
        current_user.email = user_in.email

    # Parol o'zgarishini tekshiramiz
    if user_in.password:
        if len(user_in.password) < 6:
            raise HTTPException(status_code=400, detail="Parol kamida 6 ta belgidan iborat bo'lishi kerak.")
        current_user.hashed_password = get_password_hash(user_in.password)

    db.add(current_user)
    await db.commit()
    await db.refresh(current_user)

    # Profil bilan qaytarish
    query = select(User).options(selectinload(User.teacher_profile)).where(User.id == current_user.id)
    result = await db.execute(query)
    updated_user = result.scalars().first()
    
    response_data = {"user": updated_user}
    
    if username_changed:
        access_token = create_access_token(data={"sub": updated_user.username})
        refresh_token = create_refresh_token(data={"sub": updated_user.username})
        response_data.update({
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer"
        })
        
    return response_data



@router.post("/me/upgrade-teacher", response_model=TeacherProfileResponse, summary="Foydalanuvchini O'qituvchi darajasiga oshirish")
async def upgrade_to_teacher(
    profile_in: TeacherProfileCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Foydalanuvchi profilini to'ldirib, o'ziga 'teacher' (o'qituvchi) rolini qo'shadi.
    Tizimda kurs yaratish uchun ushbu amal majburiy.
    """
    # Avval tekshiramiz o'qituvchi profili mavjudmi
    query = select(TeacherProfile).where(TeacherProfile.user_id == current_user.id)
    result = await db.execute(query)
    existing_profile = result.scalars().first()

    if existing_profile:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Siz allaqachon o'qituvchi profili yaratgansiz."
        )

    # Yangi profil yaratish
    db_profile = TeacherProfile(
        user_id=current_user.id,
        age=profile_in.age,
        specialty=profile_in.specialty,
        experience_years=profile_in.experience_years,
        phone=profile_in.phone,
        address=profile_in.address,
        telegram_username=profile_in.telegram_username,
        bio=profile_in.bio
    )
    db.add(db_profile)

    # Userga rolni qo'shish
    roles_list = list(current_user.roles or [])
    if "teacher" not in roles_list:
        roles_list.append("teacher")
        current_user.roles = roles_list
        db.add(current_user)

    await db.commit()
    await db.refresh(db_profile)
    return db_profile


@router.post("/me/upgrade-freelancer", response_model=UserResponse, summary="Foydalanuvchiga Freelancer rolini berish")
async def upgrade_to_freelancer(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Foydalanuvchiga qo'shimcha ravishda 'freelancer' rolini beradi.
    Bu rol orqali keyinchalik o'z CV e'lonini joylashtirishi mumkin.
    """
    roles_list = list(current_user.roles or [])
    if "freelancer" not in roles_list:
        roles_list.append("freelancer")
        current_user.roles = roles_list
        db.add(current_user)
        await db.commit()
        await db.refresh(current_user)
    
    # Profil bilan qaytarish
    query = select(User).options(selectinload(User.teacher_profile)).where(User.id == current_user.id)
    result = await db.execute(query)
    return result.scalars().first()
