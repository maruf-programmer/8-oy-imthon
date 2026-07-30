from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.concurrency import run_in_threadpool
import shutil
import os
import uuid
import re
import mimetypes
from urllib.parse import parse_qs, urlparse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.database.connection import get_db
from app.models.user import User, TeacherProfile
from app.models.course import Course, Video
from app.models.purchase import Purchase
from app.schemas.course import CourseCreate, CourseUpdate, CourseResponse, VideoCreate, VideoResponse
from app.core.security import get_current_user, get_optional_current_user, RoleChecker

router = APIRouter(prefix="/api/courses", tags=["Kurslar va Videolar"])

# O'qituvchilar uchun role check
require_teacher = RoleChecker(allowed_roles=["teacher"])


def get_google_drive_file_id(url: str) -> Optional[str]:
    """Google Drive linkidan file ID ni ajratib olish."""
    if not url:
        return None

    file_match = re.search(r"/file/d/([^/]+)", url)
    if file_match:
        return file_match.group(1)

    parsed = urlparse(url)
    query_id = parse_qs(parsed.query).get("id")
    if query_id:
        return query_id[0]

    return None


def to_google_drive_preview_link(url: str) -> str:
    """Drive share/download linkini iframe uchun preview linkka aylantirish."""
    file_id = get_google_drive_file_id(url)
    if not file_id:
        return url
    return f"https://drive.google.com/file/d/{file_id}/preview"


def upload_file_to_google_drive(file_path: str, original_filename: str) -> str:
    """Faylni Google Drive'ga yuklab, preview link qaytaradi."""
    if not settings.GOOGLE_SERVICE_ACCOUNT_FILE or not settings.GOOGLE_DRIVE_FOLDER_ID:
        raise RuntimeError(
            "Google Drive sozlanmagan. GOOGLE_SERVICE_ACCOUNT_FILE va GOOGLE_DRIVE_FOLDER_ID ni kiriting."
        )

    try:
        from google.oauth2 import service_account
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload
    except ImportError as exc:
        raise RuntimeError(
            "Google Drive kutubxonalari o'rnatilmagan. requirements.txt ni qayta o'rnating."
        ) from exc

    scopes = ["https://www.googleapis.com/auth/drive"]
    credentials = service_account.Credentials.from_service_account_file(
        settings.GOOGLE_SERVICE_ACCOUNT_FILE,
        scopes=scopes,
    )
    service = build("drive", "v3", credentials=credentials)

    mime_type = mimetypes.guess_type(original_filename)[0] or "video/mp4"
    metadata = {
        "name": original_filename,
        "parents": [settings.GOOGLE_DRIVE_FOLDER_ID],
    }
    media = MediaFileUpload(file_path, mimetype=mime_type, resumable=True)

    uploaded_file = service.files().create(
        body=metadata,
        media_body=media,
        fields="id",
    ).execute()
    file_id = uploaded_file["id"]

    if settings.GOOGLE_DRIVE_MAKE_PUBLIC:
        service.permissions().create(
            fileId=file_id,
            body={"role": "reader", "type": "anyone"},
            fields="id",
        ).execute()

    return f"https://drive.google.com/file/d/{file_id}/preview"

async def check_user_access_to_course(user: Optional[User], course: Course, db: AsyncSession) -> bool:
    """Foydalanuvchida kursdagi qulflangan videolarni ko'rish huquqi borligini tekshirish."""
    if not user:
        return False
    
    # SuperAdmin har doim ko'ra oladi
    if "superadmin" in (user.roles or []):
        return True
        
    # Kurs o'qituvchisi o'z kursini to'liq ko'ra oladi
    # Buning uchun o'qituvchi profilining id-sini olamiz
    query_teacher = select(TeacherProfile).where(TeacherProfile.user_id == user.id)
    res_teacher = await db.execute(query_teacher)
    teacher_prof = res_teacher.scalars().first()
    if teacher_prof and course.teacher_id == teacher_prof.id:
        return True

    # Foydalanuvchi kursni sotib olganmi?
    query_purchase = select(Purchase).where(
        Purchase.user_id == user.id,
        Purchase.course_id == course.id,
        Purchase.payment_status == "completed"
    )
    res_purchase = await db.execute(query_purchase)
    if res_purchase.scalars().first():
        return True

    return False


def mask_locked_videos(videos: List[Video], has_access: bool) -> List[dict]:
    """Qulflangan videolarning Google Drive havolasini yashirish."""
    video_list = []
    for vid in videos:
        vid_dict = {
            "id": vid.id,
            "course_id": vid.course_id,
            "title": vid.title,
            "is_locked": vid.is_locked,
            "order": vid.order,
            "price": vid.price,
            "google_drive_link": vid.google_drive_link if (not vid.is_locked or has_access) else "Sotib olingandan keyin ochiladi!"
        }
        video_list.append(vid_dict)
    return video_list


@router.get("", response_model=List[CourseResponse], summary="Barcha faol kurslarni ko'rish")
async def get_courses(
    my_only: bool = False,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Tizimdagi barcha faol (status=True) kurslarni ro'yxatini qaytaradi.
    Agar my_only=True bo'lsa va foydalanuvchi o'qituvchi bo'lsa, uning barcha (faol va nofaol) kurslarini qaytaradi.
    """
    if my_only:
        if not current_user:
            raise HTTPException(status_code=401, detail="Tizimga kirilmagan.")
        
        # O'qituvchi profilini topish
        query_teacher = select(TeacherProfile).where(TeacherProfile.user_id == current_user.id)
        res_teacher = await db.execute(query_teacher)
        teacher_prof = res_teacher.scalars().first()
        
        if not teacher_prof:
            raise HTTPException(status_code=400, detail="Siz o'qituvchi emassiz.")
            
        query = select(Course).options(selectinload(Course.videos), selectinload(Course.teacher).selectinload(TeacherProfile.user)).where(Course.teacher_id == teacher_prof.id)
    else:
        query = select(Course).options(selectinload(Course.videos), selectinload(Course.teacher).selectinload(TeacherProfile.user)).where(Course.status == True)
        
    result = await db.execute(query)
    courses = result.scalars().all()

    response_courses = []
    for course in courses:
        has_access = await check_user_access_to_course(current_user, course, db)
        course_data = {
            "id": course.id,
            "teacher_id": course.teacher_id,
            "title": course.title,
            "price": course.price,
            "description": course.description,
            "status": course.status,
            "created_at": course.created_at,
            "videos": mask_locked_videos(course.videos, has_access),
            "teacher": course.teacher
        }
        response_courses.append(course_data)
        
    return response_courses


@router.get("/{course_id}", response_model=CourseResponse, summary="Kurs tafsilotlarini olish")
async def get_course_detail(
    course_id: int,
    current_user: Optional[User] = Depends(get_optional_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Bitta kurs haqida to'liq ma'lumot. Videolari bilan birga.
    """
    query = select(Course).options(selectinload(Course.videos), selectinload(Course.teacher).selectinload(TeacherProfile.user)).where(Course.id == course_id)
    result = await db.execute(query)
    course = result.scalars().first()

    if not course:
        raise HTTPException(status_code=404, detail="Kurs topilmadi.")

    has_access = await check_user_access_to_course(current_user, course, db)
    return {
        "id": course.id,
        "teacher_id": course.teacher_id,
        "title": course.title,
        "price": course.price,
        "description": course.description,
        "status": course.status,
        "created_at": course.created_at,
        "videos": mask_locked_videos(course.videos, has_access),
        "teacher": course.teacher
    }


@router.post("", response_model=CourseResponse, summary="Yangi kurs yaratish (Istalgan foydalanuvchi)")
async def create_course(
    course_in: CourseCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Tizimda yangi kurs yaratish.
    Istalgan ro'yxatdan o'tgan foydalanuvchi kurs yarata oladi.
    Agar foydalanuvchining o'qituvchi profili bo'lmasa, u avtomatik yaratiladi va 'teacher' roli beriladi.
    """
    # Foydalanuvchining o'qituvchi profilini topamiz
    query = select(TeacherProfile).where(TeacherProfile.user_id == current_user.id)
    result = await db.execute(query)
    teacher_prof = result.scalars().first()

    if not teacher_prof:
        # Avtomatik o'qituvchi profilini yaratamiz
        teacher_prof = TeacherProfile(
            user_id=current_user.id,
            age=22,
            specialty="Dasturchi va Mentor",
            experience_years=1,
            phone=current_user.phone or "+998901234567",
            address="Toshkent sh.",
            telegram_username=f"@{current_user.username}",
            bio=f"{current_user.full_name} - Loyiha va kurslar muallifi."
        )
        db.add(teacher_prof)
        
        # Userga rolni qo'shish
        roles_list = list(current_user.roles or [])
        if "teacher" not in roles_list:
            roles_list.append("teacher")
            current_user.roles = roles_list
            db.add(current_user)
        
        await db.flush()

    db_course = Course(
        teacher_id=teacher_prof.id,
        title=course_in.title,
        price=course_in.price,
        description=course_in.description,
        status=True  # Yangi kurs avtomatik faol bo'ladi
    )
    db.add(db_course)
    await db.commit()
    
    # Expunge object from session to avoid identity map conflicts and lazy load triggers
    db.expunge(db_course)
    
    # Reload course with selectinload to load videos relation asynchronously
    query = select(Course).options(selectinload(Course.videos), selectinload(Course.teacher).selectinload(TeacherProfile.user)).where(Course.id == db_course.id)
    res = await db.execute(query)
    return res.scalars().first()


@router.put("/{course_id}", response_model=CourseResponse, summary="Kursni tahrirlash va faollashtirish")
async def update_course(
    course_id: int,
    course_in: CourseUpdate,
    current_user: User = Depends(require_teacher),
    db: AsyncSession = Depends(get_db)
):
    """
    O'qituvchi o'z kursini tahrirlashi mumkin.
    Agar kurs faollashtirilsa (status=True), tizim kursda kamida 3 ta pullik va 2 ta bepul video borligini tekshiradi.
    """
    query = select(Course).options(selectinload(Course.videos), selectinload(Course.teacher).selectinload(TeacherProfile.user)).where(Course.id == course_id)
    result = await db.execute(query)
    course = result.scalars().first()

    if not course:
        raise HTTPException(status_code=404, detail="Kurs topilmadi.")

    # O'qituvchi o'zinikiligini tekshirish
    query_teacher = select(TeacherProfile).where(TeacherProfile.user_id == current_user.id)
    res_teacher = await db.execute(query_teacher)
    teacher_prof = res_teacher.scalars().first()
    
    if not teacher_prof or course.teacher_id != teacher_prof.id:
        raise HTTPException(status_code=403, detail="Siz ushbu kursning egasi emassiz.")

    # Qiymatlarni yangilaymiz
    if course_in.title is not None:
        course.title = course_in.title
    if course_in.price is not None:
        course.price = course_in.price
    if course_in.description is not None:
        course.description = course_in.description

    # Statusni o'zgartirish qoidalari
    if course_in.status is not None:
        if course_in.status is True:
            # Kamida 3 ta locked va 2 ta public video yuklanganligini tekshiramiz
            locked_count = sum(1 for v in course.videos if v.is_locked)
            public_count = sum(1 for v in course.videos if not v.is_locked)
            
            if locked_count < 3 or public_count < 2:
                raise HTTPException(
                    status_code=400,
                    detail=f"Kursni faol holatga keltirish uchun kamida 3 ta yopiq (pullik) va 2 ta ochiq (bepul) video yuklangan bo'lishi shart! (Hozir: {locked_count} yopiq, {public_count} ochiq)"
                )
        course.status = course_in.status

    db.add(course)
    await db.commit()
    
    # Expunge object from session to avoid identity map conflicts and lazy load triggers
    db.expunge(course)
    
    # Reload course with selectinload to load videos relation asynchronously
    query = select(Course).options(selectinload(Course.videos), selectinload(Course.teacher).selectinload(TeacherProfile.user)).where(Course.id == course.id)
    res = await db.execute(query)
    return res.scalars().first()


@router.delete("/{course_id}", summary="Kursni o'chirish")
async def delete_course(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Kursni va unga tegishli barcha videolarni bazadan o'chirish.
    Faqat kurs egasi (o'qituvchi) yoki superadmin o'chira oladi.
    """
    query = select(Course).where(Course.id == course_id)
    result = await db.execute(query)
    course = result.scalars().first()

    if not course:
        raise HTTPException(status_code=404, detail="Kurs topilmadi.")

    is_admin = "superadmin" in (current_user.roles or [])
    query_teacher = select(TeacherProfile).where(TeacherProfile.user_id == current_user.id)
    res_teacher = await db.execute(query_teacher)
    teacher_prof = res_teacher.scalars().first()

    if not is_admin and (not teacher_prof or course.teacher_id != teacher_prof.id):
        raise HTTPException(status_code=403, detail="Sizda ushbu kursni o'chirish huquqi yo'q.")

    await db.delete(course)
    await db.commit()
    return {"message": "Kurs muvaffaqiyatli o'chirildi."}


# VIDEOLAR CRUD QISMI
@router.post("/{course_id}/videos", response_model=VideoResponse, summary="Kursga yangi video qo'shish")
async def add_video(
    course_id: int,
    video_in: VideoCreate,
    current_user: User = Depends(require_teacher),
    db: AsyncSession = Depends(get_db)
):
    """
    Kursga yangi video dars qo'shish.
    Faqat kurs egasi bo'lgan o'qituvchi qo'shishi mumkin.
    """
    query = select(Course).where(Course.id == course_id)
    result = await db.execute(query)
    course = result.scalars().first()

    if not course:
        raise HTTPException(status_code=404, detail="Kurs topilmadi.")

    # Egasi ekanligini tekshirish
    query_teacher = select(TeacherProfile).where(TeacherProfile.user_id == current_user.id)
    res_teacher = await db.execute(query_teacher)
    teacher_prof = res_teacher.scalars().first()

    if not teacher_prof or course.teacher_id != teacher_prof.id:
        raise HTTPException(status_code=403, detail="Siz ushbu kursning egasi emassiz.")

    db_video = Video(
        course_id=course_id,
        title=video_in.title,
        google_drive_link=to_google_drive_preview_link(video_in.google_drive_link),
        is_locked=video_in.is_locked,
        order=video_in.order,
        price=video_in.price
    )
    db.add(db_video)
    await db.commit()
    await db.refresh(db_video)
    return db_video


@router.delete("/videos/{video_id}", summary="Videoni o'chirish")
async def delete_video(
    video_id: int,
    current_user: User = Depends(require_teacher),
    db: AsyncSession = Depends(get_db)
):
    """
    Video darsni o'chirish. Faqat kurs egasi o'chira oladi.
    """
    query = select(Video).options(selectinload(Video.course)).where(Video.id == video_id)
    result = await db.execute(query)
    video = result.scalars().first()

    if not video:
        raise HTTPException(status_code=404, detail="Video topilmadi.")

    query_teacher = select(TeacherProfile).where(TeacherProfile.user_id == current_user.id)
    res_teacher = await db.execute(query_teacher)
    teacher_prof = res_teacher.scalars().first()

    if not teacher_prof or video.course.teacher_id != teacher_prof.id:
        raise HTTPException(status_code=403, detail="Ushbu videoni o'chirishga ruxsatingiz yo'q.")

    await db.delete(video)
    await db.commit()
    return {"message": "Video dars muvaffaqiyatli o'chirildi."}


# frontend uploads papkasini yaratish
UPLOAD_DIR = os.path.join("frontend", "uploads", "videos")
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/{course_id}/videos/upload", response_model=VideoResponse, summary="Kursga video fayl yuklash (Google Drive)")
async def upload_video(
    course_id: int,
    title: str = Form(...),
    order: int = Form(...),
    is_locked: bool = Form(...),
    file: UploadFile = File(...),
    current_user: User = Depends(require_teacher),
    db: AsyncSession = Depends(get_db)
):
    """
    O'qituvchi o'z kompyuteridan video fayl yuklaydi.
    Fayl Google Drive papkasiga yuklanadi va bazaga preview havolasi yoziladi.
    Ishlashi uchun GOOGLE_SERVICE_ACCOUNT_FILE va GOOGLE_DRIVE_FOLDER_ID sozlangan bo'lishi kerak.
    """
    query = select(Course).where(Course.id == course_id)
    result = await db.execute(query)
    course = result.scalars().first()

    if not course:
        raise HTTPException(status_code=404, detail="Kurs topilmadi.")

    # Egasi ekanligini tekshirish
    query_teacher = select(TeacherProfile).where(TeacherProfile.user_id == current_user.id)
    res_teacher = await db.execute(query_teacher)
    teacher_prof = res_teacher.scalars().first()

    if not teacher_prof or course.teacher_id != teacher_prof.id:
        raise HTTPException(status_code=403, detail="Siz ushbu kursning egasi emassiz.")

    # 1. Vaqtinchalik local fayl sifatida saqlash
    file_ext = os.path.splitext(file.filename)[1]
    unique_filename = f"{uuid.uuid4()}{file_ext}"
    temp_file_path = os.path.join(UPLOAD_DIR, unique_filename)
    
    try:
        with open(temp_file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        drive_url = await run_in_threadpool(
            upload_file_to_google_drive,
            temp_file_path,
            file.filename,
        )
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Videoni Google Drive'ga yuklashda xatolik yuz berdi: {e}",
        )
    finally:
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)

    print("\n" + "="*80)
    print(f"[GOOGLE DRIVE INTEGRATION] YANGI VIDEO YUKLANDI")
    print(f"[GOOGLE DRIVE INTEGRATION] Fayl nomi: {file.filename}")
    print(f"[GOOGLE DRIVE INTEGRATION] O'qituvchi ID: {current_user.id} ({current_user.full_name})")
    print(f"[GOOGLE DRIVE INTEGRATION] Preview link: {drive_url}")
    print(f"[GOOGLE DRIVE INTEGRATION] Vaqtinchalik local fayl o'chirildi.")
    print("="*80 + "\n")

    db_video = Video(
        course_id=course_id,
        title=title,
        google_drive_link=drive_url,
        is_locked=is_locked,
        order=order,
        price=0.0
    )
    db.add(db_video)
    await db.commit()
    await db.refresh(db_video)
    return db_video
