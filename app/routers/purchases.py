from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from app.database.connection import get_db
from app.models.purchase import Purchase
from app.models.course import Course
from app.models.user import User
from app.schemas.purchase import PurchaseResponse
from app.core.security import get_current_user
# Celery asinxron vazifasini import qilish (AmoCRM sinxronizatsiyasi uchun)
# from app.celery_app import sync_purchase_to_amocrm

router = APIRouter(prefix="/api/purchases", tags=["Kurs Xaridlari"])

@router.post("/{course_id}", response_model=PurchaseResponse, status_code=status.HTTP_201_CREATED, summary="Kursni sotib olish")
async def purchase_course(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Tizimda kursni sotib olish.
    Agar kurs allaqachon sotib olingan bo'lsa yoki kurs nofaol bo'lsa, xato qaytariladi.
    Muvaffaqiyatli xariddan so'ng AmoCRM'ga sotuv (Lead) ma'lumotlari Celery orqali asinxron yuboriladi.
    """
    # 1. Kursni tekshiramiz
    query_course = select(Course).where(Course.id == course_id)
    res_course = await db.execute(query_course)
    course = res_course.scalars().first()
    if not course:
        raise HTTPException(status_code=404, detail="Kurs topilmadi.")

    if not course.status:
        raise HTTPException(status_code=400, detail="Ushbu kurs hozirda nofaol holatda. Sotib olish taqiqlanadi.")

    # 2. Avval sotib olinganligini tekshiramiz
    query_exist = select(Purchase).where(
        Purchase.user_id == current_user.id,
        Purchase.course_id == course_id,
        Purchase.payment_status == "completed"
    )
    res_exist = await db.execute(query_exist)
    if res_exist.scalars().first():
        raise HTTPException(status_code=400, detail="Siz ushbu kursni allaqachon sotib olgansiz.")

    # 3. Yangi xarid yozuvini yaratamiz
    db_purchase = Purchase(
        user_id=current_user.id,
        course_id=course_id,
        price=course.price,
        payment_status="completed"
    )
    db.add(db_purchase)
    await db.commit()
    await db.refresh(db_purchase)

    # 4. AmoCRM integratsiyasi va Celery vazifasini ishga tushirish
    try:
        from app.celery_app import sync_purchase_to_amocrm
        sync_purchase_to_amocrm.delay(
            user_name=current_user.full_name,
            user_phone=current_user.phone,
            user_email=current_user.email,
            course_title=course.title,
            course_price=course.price
        )
    except Exception as e:
        print(f"Celery task ishga tushirishda xatolik: {e}")

    return db_purchase


@router.get("/my", response_model=List[PurchaseResponse], summary="Sotib olingan kurslarim")
async def get_my_purchases(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Tizimga kirgan foydalanuvchi tomonidan sotib olingan barcha faol xaridlar ro'yxatini yuklaydi.
    """
    query = select(Purchase).where(
        Purchase.user_id == current_user.id,
        Purchase.payment_status == "completed"
    ).order_by(Purchase.purchase_date.desc())
    
    result = await db.execute(query)
    purchases = result.scalars().all()
    return purchases
