import os
import json
import httpx
from typing import Optional
from app.core.config import settings

TOKEN_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "amocrm_tokens.json")

def load_tokens() -> Optional[dict]:
    """AmoCRM tokenlarini fayldan yuklash."""
    if os.path.exists(TOKEN_FILE):
        try:
            with open(TOKEN_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return None
    return None

def save_tokens(tokens: dict):
    """AmoCRM tokenlarini faylga saqlash."""
    try:
        with open(TOKEN_FILE, "w") as f:
            json.dump(tokens, f)
    except Exception as e:
        print(f"Token saqlashda xatolik: {e}")

async def exchange_code_for_tokens(code: str) -> dict:
    """
    AmoCRM OAuth2 code-ni tokenlarga (access va refresh) almashtirish.
    """
    subdomain = settings.AMOCRM_SUBDOMAIN
    if not subdomain or not settings.AMOCRM_CLIENT_ID:
        # Agar sozlamalar bo'sh bo'lsa, simulyatsiya qilamiz
        mock_tokens = {
            "access_token": "mock_access_token_12345",
            "refresh_token": "mock_refresh_token_12345",
            "expires_in": 86400,
            "created_at": 1690000000
        }
        save_tokens(mock_tokens)
        return mock_tokens

    url = f"https://{subdomain}.amocrm.ru/oauth2/access_token"
    payload = {
        "client_id": settings.AMOCRM_CLIENT_ID,
        "client_secret": settings.AMOCRM_CLIENT_SECRET,
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": settings.AMOCRM_REDIRECT_URI
    }

    async with httpx.AsyncClient() as client:
        response = await client.post(url, json=payload)
        if response.status_code != 200:
            raise Exception(f"AmoCRM token olish xatosi: {response.text}")
        tokens = response.json()
        save_tokens(tokens)
        return tokens

async def refresh_amocrm_token() -> Optional[dict]:
    """AmoCRM tokenini yangilash."""
    tokens = load_tokens()
    if not tokens or "refresh_token" not in tokens:
        return None

    subdomain = settings.AMOCRM_SUBDOMAIN
    if not subdomain or not settings.AMOCRM_CLIENT_ID:
        return tokens

    url = f"https://{subdomain}.amocrm.ru/oauth2/access_token"
    payload = {
        "client_id": settings.AMOCRM_CLIENT_ID,
        "client_secret": settings.AMOCRM_CLIENT_SECRET,
        "grant_type": "refresh_token",
        "refresh_token": tokens["refresh_token"],
        "redirect_uri": settings.AMOCRM_REDIRECT_URI
    }

    async with httpx.AsyncClient() as client:
        response = await client.post(url, json=payload)
        if response.status_code != 200:
            print(f"AmoCRM token yangilash xatosi: {response.text}")
            return None
        new_tokens = response.json()
        save_tokens(new_tokens)
        return new_tokens

async def create_lead_in_amocrm(
    user_name: str, 
    user_phone: str, 
    user_email: Optional[str], 
    course_title: str, 
    course_price: float
):
    """
    AmoCRM API orqali yangi sotuv (Lead) va Kontakt yaratish.
    Agar sozlamalar bo'lmasa, ma'lumotlarni logga yozadi va simulyatsiya qiladi.
    """
    tokens = load_tokens()
    subdomain = settings.AMOCRM_SUBDOMAIN

    # Simulyatsiya log fayli yo'li
    log_file_path = os.path.join(os.path.dirname(TOKEN_FILE), "amocrm_leads_simulated.log")

    if not tokens or not subdomain:
        # Simulyatsiya qismi
        log_message = (
            f"[AmoCRM Simulyatsiya] Yangi xarid kelib tushdi:\n"
            f"Foydalanuvchi: {user_name} (Tel: {user_phone}, Email: {user_email})\n"
            f"Kurs: '{course_title}' - Narxi: {course_price} UZS\n"
            f"Status: Lead 'Sotuv voronkasi'ga muvaffaqiyatli yuklandi.\n"
            f"-----------------------------------------\n"
        )
        with open(log_file_path, "a", encoding="utf-8") as f:
            f.write(log_message)
        print(log_message)
        return

    # Real AmoCRM API so'rovi
    headers = {
        "Authorization": f"Bearer {tokens['access_token']}",
        "Content-Type": "application/json"
    }

    # 1. Lead yaratish
    lead_url = f"https://{subdomain}.amocrm.ru/api/v4/leads"
    lead_payload = [
        {
            "name": f"Kurs xaridi: {course_title}",
            "price": int(course_price),
            "_embedded": {
                "contacts": [
                    {
                        "first_name": user_name,
                        "custom_fields_values": [
                            {
                                "field_code": "PHONE",
                                "values": [{"value": user_phone}]
                            },
                            {
                                "field_code": "EMAIL",
                                "values": [{"value": user_email or ""}]
                            }
                        ]
                    }
                ]
            }
        }
    ]

    async with httpx.AsyncClient() as client:
        response = await client.post(lead_url, json=lead_payload, headers=headers)
        if response.status_code == 401:
            # Token muddati o'tgan bo'lsa yangilaymiz
            await refresh_amocrm_token()
            tokens = load_tokens()
            headers["Authorization"] = f"Bearer {tokens['access_token']}"
            response = await client.post(lead_url, json=lead_payload, headers=headers)

        if response.status_code not in [200, 201]:
            print(f"AmoCRM lead yaratishda xatolik: {response.text}")
        else:
            print(f"AmoCRM-ga lead muvaffaqiyatli qo'shildi: {response.json()}")
