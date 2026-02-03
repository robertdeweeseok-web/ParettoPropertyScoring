FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Create data directory
RUN mkdir -p /app/data/uploads

# Environment variables
ENV DATABASE_PATH=/app/data/presets.db
ENV UPLOAD_DIR=/app/data/uploads

# Expose port
EXPOSE 8000

# Run the application
# Use PORT env var from Railway, fallback to 8000 for local dev
CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
