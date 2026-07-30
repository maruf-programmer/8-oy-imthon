# Python 3.11-slim asosi
FROM python:3.11-slim

# Ishchi katalogni belgilaymiz
WORKDIR /app

# Tizim paketlarini yangilaymiz va kerakli asboblarni o'rnatamiz
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Kutubxonalarni yuklaymiz va o'rnatamiz
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Kodlarni nusxalaymiz
COPY . .

# FastAPI ishga tushirish buyrug'i
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
