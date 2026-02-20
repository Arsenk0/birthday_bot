FROM python:3.11-slim

WORKDIR /app

# Копіюємо залежності першими (для кешування шарів Docker)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копіюємо код
COPY . .

# Том для збереження SQLite між перезапусками
VOLUME ["/app/data"]

ENV DB_PATH=/app/data/birthdays.db

CMD ["python", "bot.py"]
