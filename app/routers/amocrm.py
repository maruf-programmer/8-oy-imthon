from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession


from app.database.connection import get_db
from app.core.config import settings
from app.services.amocrm_service import exchange_code_for_tokens
from app.models.user import User
from app.core.security import RoleChecker

router = APIRouter(prefix="/api/amocrm", tags=["AmoCRM OAuth Integratsiyasi"])

# Faqat adminlar kirishi mumkin bo'lgan endpointlar uchun check
require_admin = RoleChecker(allowed_roles=["superadmin"])

@router.get("/authorize", summary="AmoCRM OAuth2 tizimiga yo'naltirish havolasi")
def authorize_amocrm():
    """
    SuperAdmin ushbu endpoint orqali AmoCRM hisobini ulash uchun yo'naltirish havolasini oladi.
    """
    subdomain = settings.AMOCRM_SUBDOMAIN
    client_id = settings.AMOCRM_CLIENT_ID
    redirect_uri = settings.AMOCRM_REDIRECT_URI

    if not subdomain or not client_id:
        return {
            "message": "AmoCRM sozlamalari aniqlanmagan. Simulyatsiya rejasi faol.",
            "mock_auth_url": f"http://localhost:8000/api/amocrm/callback?code=mock_authorization_code_12345"
        }

    auth_url = (
        f"https://www.amocrm.ru/oauth?client_id={client_id}"
        f"&redirect_uri={redirect_uri}&state=amocrm_connection"
    )
    return {"authorize_url": auth_url}


@router.get("/callback", summary="AmoCRM OAuth2 qayta qo'ng'iroq (Callback) URL")
async def amocrm_callback(
    code: str = Query(..., description="AmoCRM tomonidan yuborilgan vaqtinchalik kod"),
    state: Optional[str] = None
):
    """
    AmoCRM foydalanuvchi hisobini bog'lagandan so'ng, tizimga qaytadigan havola.
    Ushbu kod tokenlarga almashtiriladi va kelajakdagi so'rovlar uchun saqlanadi.
    """
    try:
        tokens = await exchange_code_for_tokens(code)
        return {
            "status": "success",
            "message": "AmoCRM hisobi muvaffaqiyatli bog'landi va tokenlar saqlandi!",
            "tokens_preview": {
                "access_token": tokens.get("access_token")[:10] + "...",
                "expires_in": tokens.get("expires_in")
            }
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Bog'lanishda xatolik yuz berdi: {str(e)}")


@router.post("/webhook", summary="AmoCRM Webhook xabarlarini qabul qilish")
async def amocrm_webhook(payload: dict):
    """
    AmoCRM-da status o'zgarganda (masalan lead muvaffaqiyatli sotilganda) keladigan webhook.
    Tizimda log yozib saqlaydi.
    """
    print(f"[AmoCRM Webhook] Yangi xabar keldi: {payload}")
    return {"status": "accepted"}
