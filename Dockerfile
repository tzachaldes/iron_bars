FROM python:3.12-slim

LABEL description="RebarOS full pipeline runner — PDF → extraction → grouping → table → render → export"

WORKDIR /app

# System deps for pdfplumber (uses pdfminer) and Pillow
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev \
    gcc \
    libfreetype6-dev \
    libjpeg62-turbo-dev \
    libpng-dev \
    ghostscript \
    && rm -rf /var/lib/apt/lists/*

# Python deps — no database, no web server
COPY requirements-runner.txt .
RUN pip install --no-cache-dir -r requirements-runner.txt

# Copy backend services (only the ones the runner uses)
COPY backend/app/services/ ./backend/app/services/
COPY backend/app/__init__.py ./backend/app/__init__.py

# Copy entrypoint
COPY main.py .

# Output directory (override with -v)
VOLUME /app/output

ENTRYPOINT ["python", "main.py"]
CMD ["--help"]
