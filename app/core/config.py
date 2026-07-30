import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Asosiy sozlamalar (Loyiha nomi)
    PROJECT_NAME: str = "Online Kurs Platformasi API"
    
    # Ma'lumotlar bazasi URL manzili
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", 
        "sqlite+aiosqlite:///./course.db"
    )

    
    # Redis sozlamalari
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    
    # Celery sozlamalari
    CELERY_BROKER_URL: str = os.getenv("CELERY_BROKER_URL", "pyamqp://guest:guest@localhost:5672//")
    CELERY_RESULT_BACKEND: str = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/1")
    
    # JWT sozlamalari
    JWT_SECRET: str = os.getenv("JWT_SECRET", "juda_maxfiy_kalit_12345!")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 1440  # 1 kun
    
    # AmoCRM sozlamalari
    AMOCRM_CLIENT_ID: str = os.getenv("AMOCRM_CLIENT_ID", "")
    AMOCRM_CLIENT_SECRET: str = os.getenv("AMOCRM_CLIENT_SECRET", "")
    AMOCRM_REDIRECT_URI: str = os.getenv("AMOCRM_REDIRECT_URI", "http://localhost:8000/api/amocrm/callback")
    AMOCRM_SUBDOMAIN: str = os.getenv("AMOCRM_SUBDOMAIN", "")

    # Google Drive video yuklash sozlamalari
    GOOGLE_SERVICE_ACCOUNT_FILE: str = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE", "")
    GOOGLE_DRIVE_FOLDER_ID: str = os.getenv("GOOGLE_DRIVE_FOLDER_ID", "")
    GOOGLE_DRIVE_MAKE_PUBLIC: bool = os.getenv("GOOGLE_DRIVE_MAKE_PUBLIC", "True") == "True"

    class Config:
        case_sensitive = True
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()
