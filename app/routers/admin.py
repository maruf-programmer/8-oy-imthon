from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from app.database.connection import get_db
from app.models.user import User
from app.models.purchase import Purchase
from app.models.course import Course
from app.schemas.user import UserResponse, UserUpdate
from app.core.security import RoleChecker
from app.services.stats_service import get_platform_stats, clear_stats_cache

router = APIRouter(prefix="/api/admin", tags=["SuperAdmin Dashboard va CRUD"])

# Faqat SuperAdmin kirish huquqini tekshirish
require_admin = RoleChecker(allowed_roles=["superadmin"])

@router.get("/stats", summary="Platforma statistikasini olish (Redis Kesh)")
async def get_dashboard_stats(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    SuperAdmin uchun platforma statistikasi.
    Redis keshidan tezkor o'qiladi.
    """
    stats = await get_platform_stats(db)
    return stats


@router.post("/stats/clear-cache", summary="Statistika keshini majburiy tozalash")
async def force_clear_cache(
    current_user: User = Depends(require_admin)
):
    """
    Keshda qolib ketgan statistikani tozalab yuborish.
    """
    await clear_stats_cache()
    return {"message": "Statistika keshi tozalandi."}


@router.get("/sales", summary="Barcha sotuvlar (Xaridlar) tarixini ko'rish")
async def get_sales_history(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Platformadagi barcha kurs sotuvlari ro'yxatini yuklaydi.
    Qaysi kurs kimga, qancha narxda va qachon sotilgani.
    """
    query = select(Purchase).options(
        selectinload(Purchase.user),
        selectinload(Purchase.course)
    ).order_by(Purchase.purchase_date.desc())
    
    result = await db.execute(query)
    purchases = result.scalars().all()

    sales = []
    for p in purchases:
        sales.append({
            "purchase_id": p.id,
            "user_name": p.user.full_name,
            "user_phone": p.user.phone,
            "course_title": p.course.title,
            "price": p.price,
            "date": p.purchase_date,
            "status": p.payment_status
        })
    return sales


# USER CRUD ENDPOINTLARI
@router.get("/users", response_model=List[UserResponse], summary="Barcha foydalanuvchilar ro'yxatini olish")
async def get_all_users(
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Platformadagi barcha foydalanuvchilarning to'liq ro'yxati (o'qituvchi profili bilan).
    """
    query = select(User).options(selectinload(User.teacher_profile)).order_by(User.created_at.desc())
    result = await db.execute(query)
    return result.scalars().all()


@router.get("/users/{user_id}", response_model=UserResponse, summary="Bitta foydalanuvchi ma'lumotlarini olish")
async def get_user_detail(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Bitta foydalanuvchining shaxsiy va profil ma'lumotlari.
    """
    query = select(User).options(selectinload(User.teacher_profile)).where(User.id == user_id)
    result = await db.execute(query)
    user = result.scalars().first()
    
    if not user:
        raise HTTPException(status_code=404, detail="Foydalanuvchi topilmadi.")
    return user


@router.put("/users/{user_id}", response_model=UserResponse, summary="Foydalanuvchini tahrirlash (Rollar yoki holatni o'zgartirish)")
async def update_user_by_admin(
    user_id: int,
    user_in: UserUpdate,
    roles: Optional[List[str]] = None,
    is_active: Optional[bool] = None,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Foydalanuvchi ism-sharifi, roli (user, teacher, freelancer, superadmin) yoki faollik holatini tahrirlash.
    """
    query = select(User).options(selectinload(User.teacher_profile)).where(User.id == user_id)
    result = await db.execute(query)
    user = result.scalars().first()

    if not user:
        raise HTTPException(status_code=404, detail="Foydalanuvchi topilmadi.")

    # Ma'lumotlarni tahrirlash
    if user_in.full_name is not None:
        user.full_name = user_in.full_name
    if user_in.email is not None:
        user.email = user_in.email
    if user_in.phone is not None:
        user.phone = user_in.phone
    if roles is not None:
        user.roles = roles
    if is_active is not None:
        user.is_active = is_active

    db.add(user)
    await db.commit()
    await db.refresh(user)
    
    # Keshni tozalaymiz chunki active users soni o'zgargan bo'lishi mumkin
    await clear_stats_cache()
    
    return user


@router.delete("/users/{user_id}", summary="Foydalanuvchini tizimdan o'chirish")
async def delete_user(
    user_id: int,
    current_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """
    Foydalanuvchini bazadan butunlay o'chirish (Kaskad o'chirish: profil va e'lonlari ham o'chib ketadi).
    """
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Siz o'z profilingizni o'chira olmaysiz.")

    query = select(User).where(User.id == user_id)
    result = await db.execute(query)
    user = result.scalars().first()

    if not user:
        raise HTTPException(status_code=404, detail="Foydalanuvchi topilmadi.")

    await db.delete(user)
    await db.commit()
    
    # Keshni tozalaymiz
    await clear_stats_cache()
    
    return {"message": "Foydalanuvchi tizimdan butunlay o'chirildi."}
