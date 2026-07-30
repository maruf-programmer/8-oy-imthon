# Google Drive video yuklash sozlamasi

Bu loyiha video faylni to'g'ridan-to'g'ri Google Drive papkasiga yuklashi uchun Google Drive API sozlanishi kerak.

## 1. Google Cloud sozlamasi

1.linkini ber gogle api oladigaoching.
2. Yangi project yarating yoki bor projectni tanlang.
3. APIs & Services bo'limidan Google Drive API ni yoqing.
4. Service Account yarating.
5. Service Account uchun JSON key yuklab oling.
6. JSON faylni loyiha papkasiga `google-service-account.json` nomi bilan qo'ying.

## 2. Google Drive papka sozlamasi

1. Google Drive'da videolar uchun alohida papka yarating.
2. Papkani service account emailiga Editor qilib share qiling.
3. Papka linkidan folder ID ni oling.

Misol link:

```text
https://drive.google.com/drive/folders/1AbCdEfGhIjKlMnOpQrStUvWxYz
```

Bu yerda folder ID:

```text
1AbCdEfGhIjKlMnOpQrStUvWxYz
```

## 3. Loyiha `.env` fayli

`.env.example` fayldan nusxa olib `.env` yarating va folder ID ni yozing:

```text
GOOGLE_SERVICE_ACCOUNT_FILE=google-service-account.json
GOOGLE_DRIVE_FOLDER_ID=1AbCdEfGhIjKlMnOpQrStUvWxYz
GOOGLE_DRIVE_MAKE_PUBLIC=True
```

Serverni qayta ishga tushiring. Shundan keyin video fayl yuklash Google Drive'ga boradi va saytga preview link saqlanadi.

## Qo'lda link joylash

Agar video oldindan Google Drive'ga joylangan bo'lsa, video faylning Share sozlamasini `Anyone with the link -> Viewer` qiling va linkni formaga kiriting. Dastur linkni avtomatik `preview` formatga aylantiradi.
