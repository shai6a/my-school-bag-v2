FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PYTHONUTF8=1 TZ=Asia/Jerusalem PLAYWRIGHT_BROWSERS_PATH=/ms-playwright

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends libatomic1 && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt backend/requirements.txt

RUN pip install --no-cache-dir -r backend/requirements.txt && python -m playwright install --with-deps chromium && rm -rf /var/lib/apt/lists/*

COPY backend backend
COPY frontend/dist frontend/dist

WORKDIR /app/backend

ENV PORT=8000

EXPOSE 8000

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
