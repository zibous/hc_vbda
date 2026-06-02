FROM python:3.12-slim

# Environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    TZ=Europe/Vaduz

# Labels
LABEL maintainer="Peter Siebler <peter.siebler@gmail.com>" \
      application="hc_vbda" \
      com.centurylinklabs.watchtower.enable="false" \
      dockerhand.check-update="false"  \
      dockerhand.ignore="true"

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl && \
    rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /app/data/import/done /app/logs /app/frontend/static

EXPOSE 5055

HEALTHCHECK --interval=60s --timeout=5s --retries=3 --start-period=30s \
    CMD curl -sf http://localhost:5055/api/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "5055"]
