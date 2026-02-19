# Use official Python runtime
FROM python:3.12-slim

# Set working directory
WORKDIR /app

# Install system dependencies (if needed for chromadb/sqlite)
# ChromaDB requires sqlite3 >= 3.35, usually included in python:3.10+
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first to leverage cache
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install gunicorn

# Copy all files
COPY . .

# Expose port (Render/Heroku set PORT env var, but we verify 5000 mainly)
EXPOSE 5000

# Run with Gunicorn (Production server)
CMD exec gunicorn --bind :$PORT --workers 1 --threads 8 --timeout 0 app:app
