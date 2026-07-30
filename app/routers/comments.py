from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from app.database.connection import get_db
from app.models.comment import Comment
from app.models.course import Video, Course
from app.models.user import User, TeacherProfile
from app.schemas.comment import CommentCreate, CommentResponse
from app.core.security import get_current_user
# Celery vazifasini keyinchalik import qilamiz
# from app.celery_app import send_comment_notification

router = APIRouter(prefix="/api/comments", tags=["Kommentariyalar (Izohlar)"])

@router.post("", response_model=CommentResponse, status_code=status.HTTP_201_CREATED, summary="Video ostiga izoh yozish")
async def create_comment(
    comment_in: CommentCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Video ostiga izoh yozish. Agar video pullik bo'lsa, uni faqat sotib olganlar komentariya qila oladi.
    Agar javob yozilayotgan bo'lsa (parent_comment_id berilgan), u ham tekshiriladi.
    """
    # 1. Videoni tekshiramiz
    query_video = select(Video).options(selectinload(Video.course)).where(Video.id == comment_in.video_id)
    res_video = await db.execute(query_video)
    video = res_video.scalars().first()
    if not video:
        raise HTTPException(status_code=404, detail="Video dars topilmadi.")

    # 2. Xavfsizlik: foydalanuvchi video yopiq bo'lsa unga kirish huquqi bormi?
    if video.is_locked:
        # User o'qituvchimi, adminmi yoki sotib olganmi?
        is_admin = "superadmin" in (current_user.roles or [])
        query_teacher = select(TeacherProfile).where(TeacherProfile.user_id == current_user.id)
        res_teacher = await db.execute(query_teacher)
        teacher_prof = res_teacher.scalars().first()
        is_owner = teacher_prof and video.course.teacher_id == teacher_prof.id

        # Import Purchase inline to avoid circular references
        from app.models.purchase import Purchase
        query_purchase = select(Purchase).where(
            Purchase.user_id == current_user.id,
            Purchase.course_id == video.course_id,
            Purchase.payment_status == "completed"
        )
        res_purchase = await db.execute(query_purchase)
        has_purchased = res_purchase.scalars().first() is not None

        if not (is_admin or is_owner or has_purchased):
            raise HTTPException(status_code=403, detail="Kommentariya yozish uchun avval kursni sotib olishingiz kerak.")

    # 3. Agar parent_comment_id kiritilgan bo'lsa, u bazada borligini tekshiramiz
    if comment_in.parent_comment_id:
        query_parent = select(Comment).where(Comment.id == comment_in.parent_comment_id)
        res_parent = await db.execute(query_parent)
        if not res_parent.scalars().first():
            raise HTTPException(status_code=400, detail="Javob berilayotgan izoh topilmadi.")

    # 4. Izohni yaratamiz
    db_comment = Comment(
        video_id=comment_in.video_id,
        user_id=current_user.id,
        text=comment_in.text,
        parent_comment_id=comment_in.parent_comment_id
    )
    db.add(db_comment)
    await db.commit()
    await db.refresh(db_comment)

    # 5. O'qituvchiga bildirishnoma yuborish (Celery orqali asinxron)
    try:
        from app.celery_app import send_comment_notification
        send_comment_notification.delay(
            video_title=video.title,
            comment_text=comment_in.text,
            user_name=current_user.full_name,
            teacher_user_id=video.course.teacher_id # Bu yerda o'qituvchi foydalanuvchi IDsi yuboriladi
        )
    except Exception as e:
        print(f"Celery notification xatoligi: {e}")

    # Foydalanuvchi ma'lumotlarini yuklash bilan qaytaramiz
    query_res = select(Comment).options(
        selectinload(Comment.user),
        selectinload(Comment.replies)
    ).where(Comment.id == db_comment.id)
    result = await db.execute(query_res)
    return result.scalars().first()


@router.get("/video/{video_id}", response_model=List[CommentResponse], summary="Videodagi barcha izohlarni olish")
async def get_video_comments(video_id: int, db: AsyncSession = Depends(get_db)):
    """
    Video dars ostidagi barcha asosiy izohlar va ularga yozilgan javoblar (reply) daraxtini yuklaydi.
    """
    # Faqat asosiy izohlarni olamiz (parent_comment_id is None)
    query = select(Comment).options(
        selectinload(Comment.user),
        selectinload(Comment.replies).selectinload(Comment.user)
    ).where(Comment.video_id == video_id, Comment.parent_comment_id == None).order_by(Comment.created_at.desc())
    
    result = await db.execute(query)
    comments = result.scalars().all()
    return comments
