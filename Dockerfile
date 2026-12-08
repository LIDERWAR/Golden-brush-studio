FROM python:3.12-slim

# Prevent Python from writing .pyc and buffer stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install system dependencies (curl for healthcheck, gosu for dropping root privileges)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    gcc \
    gosu \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/* \
    && addgroup --system appuser \
    && adduser --system --ingroup appuser appuser

# Install python dependencies
COPY requirements.txt /app/
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Invalidate layer cache for application code updates
ARG CACHEBUST=1
# Copy project code
COPY . /app/

# Ensure entrypoint is executable, drop privileges smoothly, and normalize line endings
RUN mkdir -p /app/staticfiles /app/media \
    && chown -R appuser:appuser /app \
    && sed -i 's/\r$//' /app/entrypoint.sh \
    && chmod +x /app/entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["/app/entrypoint.sh"]

CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000", "--workers", "3", "--timeout", "120"]
