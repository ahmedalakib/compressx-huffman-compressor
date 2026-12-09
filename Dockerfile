FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV FLASK_ENV=production
EXPOSE 5000

CMD ["python", "-c", "from app import create_app; from config import Config; create_app(Config).run(host='0.0.0.0', port=5000)"]
