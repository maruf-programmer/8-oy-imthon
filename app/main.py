from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from app.core.config import settings
from app.database.connection import engine
from app.database.base import Base

# Lifespan boshqaruvi (tizim ishga tushganda bazani yaratish va tugaganda tozalash)
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Dastur ishga tushganda jadvallarni avtomatik yaratish
    async with engine.begin() as conn:
        print("Ma'lumotlar bazasi jadvallari yaratilmoqda...")
        await conn.run_sync(Base.metadata.create_all)
        print("Jadvallar muvaffaqiyatli yaratildi.")
    yield
    # Dastur to'xtaganda dvigatelni tozalash
    await engine.dispose()

# FastAPI ilovasini yaratamiz
app = FastAPI(
    title=settings.PROJECT_NAME,
    description="Online Kurs Sotish va Freelance Platformasi API (O'zbek tilidagi hujjatlashtirish)",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS (Cross-Origin Resource Sharing) sozlamalari
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routerlarni import qilamiz
from app.routers import auth, users, courses, comments, purchases, freelance, admin, amocrm

# API routerlarini ilovaga bog'laymiz
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(courses.router)
app.include_router(comments.router)
app.include_router(purchases.router)
app.include_router(freelance.router)
app.include_router(admin.router)
app.include_router(amocrm.router)

# Frontend (HTML, CSS, JS) papkasini belgilash va ulash
frontend_dir = os.path.abspath("frontend")
if not os.path.exists(frontend_dir):
    os.makedirs(frontend_dir)

# Frontend statik fayllarni root (/) manzilda xizmat qildirish
app.mount("/", StaticFiles(directory=frontend_dir, html=True), name="static")

