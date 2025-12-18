FROM python:3.12-slim-bookworm

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy only necessary project files
COPY manage.py ./
COPY requirements.txt ./
COPY generator ./generator
COPY test_script_generator ./test_script_generator

# Collect static files
RUN python manage.py collectstatic --noinput || true

# Expose port
EXPOSE 8000

# Start Gunicorn server
CMD ["gunicorn", "test_script_generator.wsgi:application", "--bind", "0.0.0.0:8000", "--timeout", "300"]