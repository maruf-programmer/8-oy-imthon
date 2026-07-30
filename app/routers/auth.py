from datetime import timedelta
import random
import string
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.database.connection import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserResponse, Token, TokenRefreshRequest, UserRegisterResponse
from app.core.security import get_password_hash, verify_password, create_access_token, create_refresh_token
from jose import jwt, JWTError
from app.core.config import settings

router = APIRouter(prefix="/api/auth", tags=["Autentifikatsiya va Avtorizatsiya"])

@router.post("/register", response_model=UserRegisterResponse, status_code=status.HTTP_201_CREATED, summary="Foydalanuvchi bo'lib ro'yxatdan o'tish")
async def register(user_in: UserCreate, db: AsyncSession = Depends(get_db)):
    """
    Yangi foydalanuvchini ro'yxatdan o'tkazish.
    Tizim har doim avtomatik ravishda takrorlanmaydigan username va parol yaratib beradi.
    """
    # Email kiritilgan bo'lsa, uni tekshiramiz
    if user_in.email:
        query_email = select(User).where(User.email == user_in.email)
        result_email = await db.execute(query_email)
        if result_email.scalars().first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Ushbu email manzili allaqachon ro'yxatdan o'tkazilgan."
            )

    # Telefon kiritilgan bo'lsa, uni tekshiramiz
    if user_in.phone:
        query_phone = select(User).where(User.phone == user_in.phone)
        result_phone = await db.execute(query_phone)
        if result_phone.scalars().first():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Ushbu telefon raqami allaqachon ro'yxatdan o'tkazilgan."
            )

    # 1. Avtomatik takrorlanmaydigan username yaratamiz
    # Ismni tozalaymiz (faqat alfanumerik belgi va tag chiziq)
    cleaned_name = "".join(c if c.isalnum() else "_" for c in user_in.full_name.lower().strip())
    while "__" in cleaned_name:
        cleaned_name = cleaned_name.replace("__", "_")
    cleaned_name = cleaned_name.strip("_")
    if not cleaned_name:
        cleaned_name = "user"

    generated_username = ""
    for _ in range(20):
        temp_username = f"{cleaned_name}_{random.randint(1000, 9999)}"
        query_uname = select(User).where(User.username == temp_username)
        res_uname = await db.execute(query_uname)
        if not res_uname.scalars().first():
            generated_username = temp_username
            break

    if not generated_username:
        generated_username = f"user_{''.join(random.choices(string.digits, k=6))}"

    # 2. Avtomatik tasodifiy parol yaratamiz (8 belgili)
    generated_password = "".join(random.choices(string.ascii_lowercase + string.digits, k=8))

    # Yangi user yaratish
    db_user = User(
        username=generated_username,
        phone=user_in.phone,
        email=user_in.email,
        full_name=user_in.full_name,
        hashed_password=get_password_hash(generated_password),
        roles=["user"]  # Sukut bo'yicha oddiy foydalanuvchi roli
    )
    db.add(db_user)
    await db.commit()
    await db.refresh(db_user)

    return {
        "id": db_user.id,
        "username": db_user.username,
        "full_name": db_user.full_name,
        "email": db_user.email,
        "phone": db_user.phone,
        "generated_username": generated_username,
        "generated_password": generated_password
    }


@router.post("/login", response_model=Token, summary="Tizimga kirish (Token olish)")
async def login(form_data: OAuth2PasswordRequestForm = Depends(), db: AsyncSession = Depends(get_db)):
    """
    Foydalanuvchi username va paroli orqali tizimga kiradi.
    FastAPI OAuth2 spetsifikatsiyasiga ko'ra form_data.username foydalanuvchining username sifatida ishlatiladi.
    """
    query = select(User).where(User.username == form_data.username)
    result = await db.execute(query)
    user = result.scalars().first()

    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Foydalanuvchi nomi yoki parol xato kiritildi.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token = create_access_token(data={"sub": user.username})
    refresh_token = create_refresh_token(data={"sub": user.username})
    return {"access_token": access_token, "refresh_token": refresh_token, "token_type": "bearer"}


@router.post("/refresh", response_model=Token, summary="Access tokenni yangilash (Refresh token orqali)")
async def refresh_token(token_data: TokenRefreshRequest, db: AsyncSession = Depends(get_db)):
    """
    Refresh token yordamida yangi access token olish.
    """
    try:
        payload = jwt.decode(token_data.refresh_token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        username: str = payload.get("sub")
        token_type: str = payload.get("type")
        if username is None or token_type != "refresh":
            raise HTTPException(status_code=401, detail="Refresh token noto'g'ri.")
    except JWTError:
        raise HTTPException(status_code=401, detail="Refresh token yaroqsiz yoki muddati o'tgan.")

    query = select(User).where(User.username == username)
    result = await db.execute(query)
    user = result.scalars().first()

    if not user:
        raise HTTPException(status_code=401, detail="Foydalanuvchi topilmadi.")

    access_token = create_access_token(data={"sub": user.username})
    new_refresh_token = create_refresh_token(data={"sub": user.username})
    return {"access_token": access_token, "refresh_token": new_refresh_token, "token_type": "bearer"}


@router.post("/register-admin", response_model=UserResponse, status_code=status.HTTP_201_CREATED, summary="SuperAdmin ro'yxatdan o'tishi (Maxsus)")
async def register_admin(user_in: UserCreate, secret_key: str, db: AsyncSession = Depends(get_db)):
    """
    Tizim uchun yangi SuperAdmin ro'yxatdan o'tkazish.
    Buning uchun maxsus 'secret_key' talab etiladi.
    """
    # Maxsus kodni tekshiramiz
    if secret_key != "admin_kod_9988":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Noto'g'ri maxfiy kalit. Admin yaratish taqiqlanadi."
        )

    # Username tekshiruvi
    query = select(User).where(User.username == user_in.username)
    result = await db.execute(query)
    if result.scalars().first():
        raise HTTPException(status_code=400, detail="Foydalanuvchi nomi (username) band.")

    db_admin = User(
        username=user_in.username,
        phone=user_in.phone,
        email=user_in.email,
        full_name=user_in.full_name,
        hashed_password=get_password_hash(user_in.password),
        roles=["user", "superadmin"]  # Admin roli beriladi
    )
    db.add(db_admin)
    await db.commit()
    await db.refresh(db_admin)
    return db_admin

