from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from app.core.config import settings

# Asinxron ma'lumotlar bazasi dvigateli (Engine)
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=True,  # SQL so'rovlarni konsolda chop etish (ishlab chiqish uchun qulay)
    future=True
)

# Asinxron sessiyalar generatori (SessionMaker)
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# SQLAlchemy modellar uchun asosiy klass
Base = declarative_base()

# FastAPI routerlarda dependency (bog'liqlik) sifatida ishlatiladigan DB sessiyasi
async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
