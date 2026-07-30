import os
import asyncio
from celery import Celery
from app.core.config import settings

# Celery ilovasini sozlash (RabbitMQ broker va Redis backend)
celery = Celery(
    "tasks",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND
)

# Celery konfigini sozlash (O'zbekcha izohlar bilan)
celery.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Tashkent",
    enable_utc=True,
    task_always_eager=os.getenv("CELERY_ALWAYS_EAGER", "True") == "True"
)


@celery.task(name="app.celery_app.send_comment_notification")
def send_comment_notification(video_title: str, comment_text: str, user_name: str, teacher_user_id: int):
    """
    Video ostiga izoh yozilganda o'qituvchiga bildirishnoma yuborish (simulyatsiya).
    Ma'lumotlar celery_notifications.log fayliga yoziladi.
    """
    log_dir = os.path.dirname(os.path.dirname(__file__))
    log_file = os.path.join(log_dir, "celery_notifications.log")
    
    notification_msg = (
        f"[BILDIRISHNOMA] O'qituvchi ID: {teacher_user_id} uchun:\n"
        f"Foydalanuvchi {user_name} sizning '{video_title}' nomli videongiz ostiga izoh qoldirdi:\n"
        f"\"{comment_text}\"\n"
        f"-----------------------------------------\n"
    )
    
    with open(log_file, "a", encoding="utf-8") as f:
        f.write(notification_msg)
    
    print(notification_msg)
    return "Notification sent successfully."


@celery.task(name="app.celery_app.sync_purchase_to_amocrm")
def sync_purchase_to_amocrm(user_name: str, user_phone: str, user_email: str, course_title: str, course_price: float):
    """
    Xarid ma'lumotlarini AmoCRM-ga asinxron sinxronlashtirish.
    Celery worker sinxron muhitda ishlaydi, shuning uchun asinxron funksiyani asyncio.run orqali chaqiramiz.
    """
    from app.services.amocrm_service import create_lead_in_amocrm
    
    # Asinxron funksiyani ishga tushiramiz
    asyncio.run(
        create_lead_in_amocrm(
            user_name=user_name,
            user_phone=user_phone,
            user_email=user_email,
            course_title=course_title,
            course_price=course_price
        )
    )
    return "AmoCRM sync completed."
