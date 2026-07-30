import json
import redis.asyncio as aioredis
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import func

from app.core.config import settings
from app.models.user import User, TeacherProfile
from app.models.course import Course
from app.models.purchase import Purchase

# Redis klienti
redis_client = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
CACHE_KEY = "platform_stats"
CACHE_EXPIRE = 300  # 5 daqiqa (kesh yashash muddati)

async def get_platform_stats(db: AsyncSession) -> dict:
    """
    Kesh-Aside Pattern yordamida platforma statistikasini olish.
    Agar ma'lumotlar Redis keshida bo'lsa, ularni qaytaradi.
    Bo'lmasa, ma'lumotlar bazasidan hisoblab keshga saqlaydi.
    """
    try:
        # 1. Keshdan tekshiramiz
        cached_stats = await redis_client.get(CACHE_KEY)
        if cached_stats:
            print("Statistika keshdan olindi (Redis).")
            return json.loads(cached_stats)
    except Exception as e:
        # Redis ulanishida xato bo'lsa, log yozib bazadan o'qishda davom etamiz
        print(f"Redis keshini o'qishda xatolik: {e}")

    # 2. Bazadan hisoblash
    print("Statistika ma'lumotlar bazasidan hisoblanmoqda...")
    
    # Umumiy foydalanuvchilar soni
    user_count_query = select(func.count(User.id))
    user_res = await db.execute(user_count_query)
    total_users = user_res.scalar() or 0

    # Faol foydalanuvchilar soni
    active_user_query = select(func.count(User.id)).where(User.is_active == True)
    active_user_res = await db.execute(active_user_query)
    active_users = active_user_res.scalar() or 0

    # O'qituvchilar soni
    teacher_query = select(func.count(TeacherProfile.id))
    teacher_res = await db.execute(teacher_query)
    total_teachers = teacher_res.scalar() or 0

    # Umumiy kurslar soni
    course_query = select(func.count(Course.id))
    course_res = await db.execute(course_query)
    total_courses = course_res.scalar() or 0

    # Sotilgan kurslar soni (Xaridlar)
    purchase_query = select(func.count(Purchase.id)).where(Purchase.payment_status == "completed")
    purchase_res = await db.execute(purchase_query)
    sold_courses = purchase_res.scalar() or 0

    # Sertifikatlar soni (Sotilgan kurslarning 70% ga simulyatsiya qilamiz)
    total_certificates = int(sold_courses * 0.7)

    stats = {
        "total_users": total_users,
        "active_users": active_users,
        "total_teachers": total_teachers,
        "total_courses": total_courses,
        "sold_courses": sold_courses,
        "total_certificates": total_certificates
    }

    # 3. Keshga yozamiz
    try:
        await redis_client.setex(CACHE_KEY, CACHE_EXPIRE, json.dumps(stats))
        print("Yangi statistika keshga yozildi.")
    except Exception as e:
        print(f"Redis keshiga yozishda xatolik: {e}")

    return stats


async def clear_stats_cache():
    """Statistika o'zgarganda (masalan xarid bo'lganda) keshni tozalash."""
    try:
        await redis_client.delete(CACHE_KEY)
        print("Statistika keshi tozalandi.")
    except Exception as e:
        print(f"Redis keshini tozalashda xatolik: {e}")
