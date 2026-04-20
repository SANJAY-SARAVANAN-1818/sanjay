# Vitscan AI — Flask + Gunicorn (Linux containers)
FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    VITSCAN_DATA_DIR=/data

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        libglib2.0-0 \
        libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Application code, templates, and root-level static assets (Flask static_folder = project root)
COPY . .

RUN mkdir -p /data/uploads /data/reports

# Render (and many hosts) set PORT; local Docker defaults to 8000
EXPOSE 8000

CMD gunicorn --bind 0.0.0.0:${PORT:-8000} --workers 2 --timeout 120 app:app
